"""PROTOCOL.md, Extensions XXII: fastest route from the first to the last recorded position of each eVED trip, on the road map of May 2018.
Speeds and penalties are those of the car profile of OSRM v5.27.1 (profiles/car.lua). No value is tuned to the trips.
python route_plan.py   ->  results/route/plans.csv (needs data/route_gps.parquet from route_gps.py and the map)"""
import json, math, os, pickle, time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
MAP = os.environ.get("ROAD_MAP", "../../datasets/osm_ann_arbor/ann_arbor_2018-05-01.json"); LAT0 = 42.27; KY = 111.132e3; KX = 111.320e3 * math.cos(math.radians(LAT0))
SPEED = dict(motorway=90, motorway_link=45, trunk=85, trunk_link=40, primary=65, primary_link=30, secondary=55, secondary_link=25, tertiary=40, tertiary_link=20, unclassified=25, residential=25, living_street=10, service=15, road=10)
REDUCTION, LIGHT, TURN, BIAS, UTURN, SIDE = .8, 2., 7.5, 1.075, 20., .8


def limit(s):
    """maxspeed tag in km/h, or None"""
    if not s: return None
    a = s.split(";")[0].strip().split(); 
    try: v = float(a[0])
    except (ValueError, IndexError): return None
    return v * 1.609344 if len(a) > 1 and a[1] == "mph" or "mph" in s else v


def turn(angle, light, several):
    """duration of a turn in seconds, function process_turn of the profile. angle: degrees, 0 straight on, positive to the right"""
    t = LIGHT if light else 0.
    if several:
        if angle >= 0: t += TURN / (1 + math.exp(-((13 / BIAS) * angle / 180 - 6.5 * BIAS)))
        else: t += TURN / (1 + math.exp(-((13 * BIAS) * -angle / 180 - 6.5 / BIAS)))
    return t + (UTURN if abs(abs(angle) - 180) < 1e-6 else 0.)


def load():
    e = json.load(open(MAP, encoding="utf8"))["elements"]; P, light, barrier = {}, set(), set()
    for x in e:
        if x["type"] == "node":
            P[x["id"]] = (x["lon"] * KX, x["lat"] * KY)
            if x.get("tags", {}).get("highway") == "traffic_signals": light.add(x["id"])
    W = []
    for x in e:
        if x["type"] != "way": continue
        g = x["tags"]; h = g["highway"]
        if h not in SPEED or g.get("area") == "yes" or g.get("service") == "emergency_access": continue
        acc = next((g[k] for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in g), None)
        if acc in ("no", "agricultural", "forestry", "emergency", "psv"): continue
        one = next((g[k] for k in ("oneway:motorcar", "oneway") if k in g), None); f, b = True, True
        if one in ("yes", "1", "true"): b = False
        elif one == "-1": f = False
        elif one is None and (h == "motorway" or g.get("junction") in ("roundabout", "circular")): b = False
        v = limit(g.get("maxspeed")); v = v * REDUCTION if v else SPEED[h]; rate = 1.
        if h == "service" and g.get("service") in ("alley", "parking", "parking_aisle", "driveway", "drive-through"): rate *= .5
        if g.get("side_road") == "yes": rate *= SIDE
        if acc in ("private", "delivery", "destination", "customers"): rate *= .1
        W.append((x["id"], [n for n in x["nodes"] if n in P], v / 3.6, rate, f, b))
    R = [x for x in e if x["type"] == "relation" and x.get("tags", {}).get("restriction")]; return P, light, W, R


class Roads:
    """directed segments between neighbouring map points; the search runs over segments, so turns cost time and can be forbidden"""
    def __init__(s):
        P, light, W, R = load(); A, B, L, D, C, way = [], [], [], [], [], []; rev = {}
        for w, ns, v, rate, f, b in W:
            for i, j in zip(ns[:-1], ns[1:]):
                if i == j: continue
                d = math.dist(P[i], P[j])
                for a, c, ok in ((i, j, f), (j, i, b)):
                    if ok: A.append(a); B.append(c); L.append(d); D.append(d / v); C.append(d / v / rate); way.append(w)
        n = len(A); s.a = np.array([P[x] for x in A]); s.b = np.array([P[x] for x in B]); s.L, s.D, s.C = map(np.array, (L, D, C)); out = defaultdict(list)
        for i, x in enumerate(A): out[x].append(i)
        ban, only = set(), {}
        for x in R:
            m = {r: [q["ref"] for q in x["members"] if q["role"] == r] for r in ("from", "via", "to")}; via = [q["ref"] for q in x["members"] if q["role"] == "via" and q["type"] == "node"]; k = x["tags"]["restriction"]
            if len(via) != 1 or not m["from"] or not m["to"]: continue
            for fr in m["from"]:
                for to in m["to"]: (ban.add((fr, via[0], to)) if k.startswith("no_") else only.setdefault((fr, via[0]), set()).add(to))
        I, J, T = [], [], []; nb = defaultdict(set)
        for i, j in zip(A, B): nb[i].add(j); nb[j].add(i)
        ang = np.degrees(np.arctan2(s.b[:, 1] - s.a[:, 1], s.b[:, 0] - s.a[:, 0]))
        for i in range(n):
            x = B[i]; several = len(nb[x]) > 2; o = only.get((way[i], x))
            for j in out[x]:
                back = B[j] == A[i]
                if back and len(nb[x]) > 1 and not several: continue            # no turning round in the middle of a road
                if (way[i], x, way[j]) in ban or (o and way[j] not in o): continue
                t = 180. if back else (ang[i] - ang[j] + 180) % 360 - 180; I.append(i); J.append(j); T.append(turn(t, x in light, several))
        I, J, T = np.array(I), np.array(J), np.array(T); s.n = n; s.I, s.J, s.T = I, J, T; s.G = csr_matrix((s.C[J] + T + 1e-9, (I, J)), shape=(n, n)); s.back = s.G.T.tocsr(); s.TD = csr_matrix((T + 1e-9, (I, J)), shape=(n, n))
        k = np.maximum(np.ceil(s.L / 20).astype(int), 1); s.owner = np.repeat(np.arange(n), k); q = np.concatenate([(np.arange(m) + .5) / m for m in k]); s.tree = cKDTree(s.a[s.owner] + q[:, None] * (s.b - s.a)[s.owner])

    def snap(s, p, far=100.):
        """segments whose road is nearest to p (both directions), with the position on the segment; None if none within 100 m"""
        c = np.unique(s.owner[s.tree.query_ball_point(p, far + 15)])
        if not len(c): return None
        v = s.b[c] - s.a[c]; u = np.clip(((p - s.a[c]) * v).sum(1) / (v ** 2).sum(1), 0, 1); d = np.hypot(*(s.a[c] + u[:, None] * v - p).T); m = d.min()
        return None if m > far else (c[d <= m + .5], u[d <= m + .5], m)

    def route(s, p, q):
        """length (m) and duration (s) of the fastest route from p to q, or None; and the distances to the road"""
        a, b = s.snap(p), s.snap(q)
        if a is None or b is None: return None
        best = (np.inf,)
        for i, u in zip(*a[:2]):
            c, prev = dijkstra(s.G, indices=i, return_predecessors=True)
            for j, w in zip(*b[:2]):
                if i == j and w >= u: x = (s.C[i] * (w - u), s.L[i] * (w - u), s.D[i] * (w - u))
                else:
                    if i == j:                                                   # behind the start on the same road: round and back to its beginning
                        z = s.back[j]; k = z.indices[z.indices != j]; v = c[k] + z.data[z.indices != j]
                        if not len(k) or not np.isfinite(v.min()): continue
                        total, P = v.min(), [j, k[v.argmin()]]
                    else:
                        if not np.isfinite(c[j]): continue
                        total, P = c[j], [j]
                    cost = total + s.C[i] * (1 - u) - s.C[j] * (1 - w)
                    if cost >= best[0]: continue
                    while P[-1] != i: P.append(prev[P[-1]])
                    P = P[::-1]; m = P[1:-1]; x = (cost, s.L[i] * (1 - u) + s.L[m].sum() + s.L[j] * w, s.D[i] * (1 - u) + s.D[m].sum() + s.D[j] * w + sum(s.TD[k, l] for k, l in zip(P[:-1], P[1:])))
                if x[0] < best[0]: best = x
        return None if len(best) == 1 else (best[1], best[2], a[2], b[2])


R, SAVED = None, "data/roads.pkl"                       # built here in each run
def start():
    global R; R = pickle.load(open(SAVED, "rb"))


def one(a):
    v, t, p, q = a; r = R.route(np.array(p), np.array(q)); return dict(veh=v, trip=t) | (dict(plan_m=np.nan) if r is None else dict(plan_m=r[0], plan_s=r[1], snap_start=r[2], snap_end=r[3]))


def ends(g):
    x, y, t = g.lon.to_numpy() * KX, g.lat.to_numpy() * KY, g.ms.to_numpy() / 1e3; step = np.hypot(np.diff(x), np.diff(y)); gap = (step > 500) & (np.diff(t) > 30); moved = np.r_[True, step > 0]
    return pd.Series(dict(x0=x[0], y0=y[0], x1=x[-1], y1=y[-1], apart=math.hypot(x[-1] - x[0], y[-1] - y[0]), gap=bool(gap.any()), track_m=step.sum(), longest_gap_s=float(np.diff(t).max()), minutes=(t[-1] - t[0]) / 60, ends_ok=bool(moved[-1])))


if __name__ == "__main__":
    t0 = time.time(); os.makedirs("results/route", exist_ok=True); g = pd.read_parquet("data/route_gps.parquet"); e = g.groupby(["veh", "trip"]).apply(ends, include_groups=False).reset_index(); print(len(e), "trips", round(time.time() - t0), "s", flush=True)
    J = [(r.veh, r.trip, (r.x0, r.y0), (r.x1, r.y1)) for r in e.itertuples() if r.apart >= 300 and not r.gap]
    pickle.dump(Roads(), open(SAVED, "wb")); print("map ready", round(time.time() - t0), "s", flush=True)
    with ProcessPoolExecutor(6, initializer=start) as ex: D = pd.DataFrame(ex.map(one, J, chunksize=20))
    e = e.merge(D, on=["veh", "trip"], how="left"); e["why"] = np.select([e.apart < 300, e.gap, e.plan_m.isna()], ["round trip", "gap", "no route"], "used")
    e.drop(columns=["x0", "y0", "x1", "y1", "ends_ok"]).to_csv("results/route/plans.csv", index=False); print(e.why.value_counts().to_string()); print(round(time.time() - t0), "s")

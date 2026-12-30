"""PROTOCOL.md, Extensions XXV, V2: the bound is computed again when the car leaves the planned route. Recorded eVED trips of five development types.
python route_change.py --inputs=L1 points   remaining fastest route after every 500 m   -> data/route_points.parquet (holds positions along trips; not public)
python route_change.py --inputs=L1 test     -> results/review5/route_change.csv, route_change_runs.csv"""
import ast, copy, json, math, os, pickle, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import route_plan as RP
from scipy.sparse.csgraph import dijkstra
SAVED = "data/roads_change.pkl"; STEP, REL, ABS = 500., 1.2, 500.; OUT = "results/review5/"; PTS = "data/route_points.parquet"


def to_go(R, p, points):
    """length (m) and duration (s) of the fastest route from each point to p (nan if a point is not near a road)"""
    b = R.snap(p); best = [(np.inf, np.nan, np.nan)] * len(points)
    if b is None: return best
    S = [R.snap(q) for q in points]
    for j, w in zip(*b[:2]):
        c, nxt = dijkstra(R.back, indices=j, return_predecessors=True)                         # cost from the end of a segment to the end of segment j
        for n, a in enumerate(S):
            if a is None: continue
            for i, u in zip(*a[:2]):
                if i == j and w >= u: x = (R.C[i] * (w - u), R.L[i] * (w - u), R.D[i] * (w - u))
                elif i == j or not np.isfinite(c[i]): continue
                else:
                    cost = c[i] + R.C[i] * (1 - u) - R.C[j] * (1 - w)
                    if cost >= best[n][0]: continue
                    L, D, k = R.L[i] * (1 - u), R.D[i] * (1 - u), i
                    while k != j: m = nxt[k]; D += R.TD[k, m] + (R.D[m] if m != j else R.D[j] * w); L += R.L[m] if m != j else R.L[j] * w; k = m
                    x = (cost, L, D)
                if x[0] < best[n][0]: best[n] = x
    return best


R = None
def start():
    global R; R = pickle.load(open(SAVED, "rb"))


def trip(a):
    v, t, x, y, ms, sp, soc, km = a; s = np.r_[0, np.cumsum(np.maximum(np.diff(ms) / 1e3, 0) * (sp[1:] + sp[:-1]) / 7.2)]
    if s[-1] <= 0: return []
    s *= km * 1000 / s[-1]; at = np.arange(0, s[-1], STEP); i = np.minimum(np.searchsorted(s, at), len(s) - 1); g = to_go(R, np.array((x[-1], y[-1])), [np.array((x[k], y[k])) for k in i])
    return [dict(veh=v, trip=t, driven=s[k], minutes=(ms[k] - ms[0]) / 6e4, soc=soc[k], left=z[1], left_s=z[2]) for k, z in zip(i, g)]


def points():
    P = pd.read_csv("results/route/plans.csv"); P = P[P.why == "used"].astype(dict(veh=int, trip=int)); T = pd.read_parquet("data/trips.parquet"); T = T[T.source == "eVED"]; km = dict(zip(zip(T.vehicle_id.str[4:].astype(int), T.trip_id.astype(int)), T.dist_km)); g = pd.read_parquet("data/route_gps.parquet").astype(dict(veh=int, trip=int)); use = set(zip(P.veh, P.trip)); e = pd.read_parquet("data/eved_ev_phev_rows.parquet", columns=["VehId", "Trip", "Timestamp(ms)", "HV Battery SOC[%]"]); e.columns = ["veh", "trip", "ms", "soc"]; e = e.astype(dict(veh=int, trip=int)).drop_duplicates(["veh", "trip", "ms"])
    g = g.merge(e, on=["veh", "trip", "ms"], how="left"); J = []
    for k, d in g.groupby(["veh", "trip"], sort=False):
        if k in use: q = d.soc.ffill().bfill().to_numpy(); J.append((*k, d.lon.to_numpy() * RP.KX, d.lat.to_numpy() * RP.KY, d.ms.to_numpy(), d.speed.fillna(0).to_numpy(), q, km[k]))
    if "--few" in sys.argv: J = J[::60]
    if not os.path.exists(SAVED): pickle.dump(RP.Roads(), open(SAVED, "wb"))
    t0 = time.time()
    with ProcessPoolExecutor(6, initializer=start) as ex: D = pd.DataFrame(sum(ex.map(trip, J, chunksize=8), []))
    D.to_parquet(PTS, index=False); D = D.merge(P[["veh", "trip", "plan_m", "plan_s"]], on=["veh", "trip"]); z = D[D.driven == 0]; print(len(J), "trips", len(D), "points", round(time.time() - t0), "s | first point against the saved plan, share within 1 m:", round(float(((z.left - z.plan_m).abs() < 1).mean()), 4), "| points without a route", round(float(D.left.isna().mean()), 4), "| trips without SOC", D[D.soc.isna()].groupby(["veh", "trip"]).ngroups)


def changes(D, plan):
    """points at which the bound is computed again: driven + remaining more than 1.2 times the plan in use and at least 0.5 km longer"""
    out = []
    for r in D.itertuples():
        if r.left == r.left and r.driven > 0 and r.driven + r.left > REL * plan and r.driven + r.left - plan >= ABS: out.append(r); plan = r.driven + r.left
    return out


def test_job(p):
    import torch; torch.set_num_threads(2); sys.argv = ["", "--inputs=L1", "dev", "clean"]
    import final_test as F, clean_run as Q, rwth_test as W, route_planner_test as RT, fleet_core as C; E = F.E; T = E.T.copy(); D = RT.pairs(); D = D[D.why == "used"].copy(); D.index = pd.MultiIndex.from_arrays([D.vehicle_id, D.trip_id.astype(str)]); G = D.reindex(pd.MultiIndex.from_arrays([T.vehicle_id, T.trip_id.astype(str)])); has = G.plan_km.notna().to_numpy(); N = T.copy(); N.loc[has, "dist_km"], N.loc[has, "eta_min"] = G.plan_km.to_numpy()[has], G.plan_min.to_numpy()[has]; N["plan_speed"] = N.dist_km / (N.eta_min / 60); N["e_phys"] = E.physics_kwh(N)
    S = T[T.platform != p]; ok = has & (T.platform == p).to_numpy(); cfg = ast.literal_eval(json.load(open(f"results/ext_partial_L1/{p}.json"))["cfg"]); z = Q.oof(S, cfg); X = N[ok].assign(fd=G.fd.to_numpy()[ok], plan_m=1000 * G.plan_km.to_numpy()[ok], real_km=G.dist_km.to_numpy()[ok]); X["end_time"] = X.start_time + pd.to_timedelta(X.duration_min, unit="min"); X = X.sort_values("start_time", kind="stable").reset_index(drop=True); n = len(X)
    o, k = W.ended(X.start_time.to_numpy(), X.end_time.to_numpy()); k = np.minimum(k, np.arange(n)); e, d = X.batt_energy_kwh.abs().to_numpy(), X.dsoc.to_numpy() / 100; g = (d >= .03) & np.isfinite(e); c = lambda v: np.r_[0, np.cumsum(np.where(g, v, 0)[o])][k]; X["cap_kwh"] = (c(e) + E.M_CAP * float(np.median(E.cap.drop(p)))) / (c(d) + E.M_CAP); X["y_e"] = X.dsoc * X.cap_kwh / 100
    P = pd.read_parquet(PTS).set_index(["veh", "trip"]).sort_index(); H = []                       # rows of the remaining routes: first and last recalculation
    for i, r in enumerate(X.itertuples()):
        a = changes(P.loc[[(int(r.vehicle_id[4:]), int(r.trip_id))]], r.plan_m)
        for w, q in (("first", a[0]), ("last", a[-1])) if a else (): H.append(dict(i=i, which=w, times=len(a), left_km=q.left / 1000, left_min=q.left_s / 60, driven_km=q.driven / 1000, used=r.soc_start - q.soc, soc=q.soc))
    H = pd.DataFrame(H); Y = X.iloc[H.i].reset_index(drop=True); Y["dist_km"], Y["eta_min"], Y["soc_start"] = np.maximum(H.left_km, .05), np.maximum(H.left_min, .1), H.soc; Y["plan_speed"] = Y.dist_km / (Y.eta_min / 60); Y["e_phys"] = E.physics_kwh(Y); O, U = [], []
    for s in range(3):
        net, sc, med = E._b3_train(S, s, *cfg[0])[:3]; o1 = W.online(net, sc, med, X, *cfg[1]); nt = copy.deepcopy(net); A, B = [torch.tensor(sc.transform(v[E.FE].fillna(med)), dtype=torch.float32) for v in (X, Y)]; ye = torch.tensor(X.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(nt.body[2].parameters(), lr=cfg[1][0]); done = 0; o2 = np.zeros((len(Y), 3)); rows = [np.flatnonzero(H.i.to_numpy() == i) for i in range(n)]
        for i in range(n):
            for j in o[done:k[i]]:
                for _ in range(int(cfg[1][1])): opt.zero_grad(); E.pinball(nt(A[j:j+1]), ye[j:j+1]).backward(); opt.step()
            done = max(done, k[i])
            with torch.no_grad():
                assert np.abs(np.sort(nt(A[i:i+1]).numpy()[0]) * 100 / X.cap_kwh[i] - o1[i]).max() < 1e-4
                for q in rows[i]: o2[q] = np.sort(nt(B[q:q+1]).numpy()[0]) * 100 / X.cap_kwh[i]
        r = z | dict(y=X.dsoc.to_numpy(), km=X.dist_km.to_numpy(), plan=X.dist_km.to_numpy(), veh=X.vehicle_id.to_numpy().astype(str), start=X.start_time.to_numpy(), end=X.end_time.to_numpy()) | {f"o_{t}": o1 for t in range(3)}; x = C.Rec(r); assert (x.idx == np.arange(n)).all(); lim = C.limits(n); y = x.y
        for m in ("OQRNN", "CQRmix", "Constant 0.02, scaled", "Main"):
            hi = x.method(0, lim, m)[1]; sq = lambda v: np.sqrt(2 + np.maximum(v, 0)) if m in ("Main", "Constant 0.02, scaled") else np.ones(len(v)); add = (hi - o1[:, 2]) / sq(o1[:, 1]); new = {w: hi.copy() for w in ("first", "last")}
            for w in new: q = np.flatnonzero(H.which.to_numpy() == w); i = H.i.to_numpy()[q]; new[w][i] = np.clip(H.used.to_numpy()[q] + o2[q, 2] + sq(o2[q, 1]) * add[i], -10, 100)
            O.append(pd.DataFrame(dict(type=p, seed=s, method=m, trip=np.arange(n), y=y, departure=hi, first=new["first"], last=new["last"], fd=X.fd, km=X.real_km)).merge(H[H.which == "first"].rename(columns=dict(i="trip"))[["trip", "times", "left_km", "driven_km"]], on="trip", how="left").assign(soc0=X.soc_start.to_numpy()))
    print(p, n, "trips", (H.which == "first").sum(), "with a noticed change", flush=True); return pd.concat(O)


def test():
    with ProcessPoolExecutor(3) as ex: D = pd.concat(ex.map(test_job, ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L"]), ignore_index=True)
    D.to_parquet("data/route_change_trips.parquet", index=False); report()


def report():
    D = pd.read_parquet("data/route_change_trips.parquet"); D["noticed"] = D.times.notna(); D["ahead"] = D.left_km / (D.left_km + D.driven_km); O = []
    G = dict(all=np.ones(len(D), bool), noticed=D.noticed, unnoticed=~D.noticed, **{"above 1.2": D.fd > 1.2, "above 1.5": D.fd > 1.5, "above 1.2, noticed": (D.fd > 1.2) & D.noticed})
    for (p, s, m), d in D.groupby(["type", "seed", "method"]):
        for g, w in G.items():
            q = d[w.loc[d.index] if hasattr(w, "loc") else w[d.index]]
            if not len(q): continue
            O.append(dict(type=p, seed=s, method=m, group=g, n=len(q), ahead=q.ahead.median(), ahead_km=q.left_km.median(), times=q.times.mean(), leave=(q.soc0 - q.departure >= 10).mean()) | {f"{k}_{b}": v for b in ("departure", "first", "last") for k, v in dict(miss=(q.y > q[b]).mean(), severe=(q.y - q[b] > 5).mean(), over=np.maximum(q[b] - q.y, 0).mean(), shortfall=np.maximum(q.y - q[b], 0).mean()).items()})
    O = pd.DataFrame(O); O.to_csv(OUT + "route_change_runs.csv", index=False); c = [k for k in O.columns if k not in ("type", "seed", "method", "group", "n")]; W = O.assign(**{k: O[k] * O.n for k in c}).groupby(["group", "method"], sort=False)[c + ["n"]].sum(min_count=1); pooled = W[c].div(W.n, axis=0).assign(n=W.n / 3); pooled.to_csv(OUT + "route_change.csv"); pd.set_option("display.width", 250); print("pooled over the trips of the five types"); print(pooled.round(4).T.to_string()); print(O[(O.method == "Main") & O.group.isin(["all", "above 1.2", "above 1.5"])].groupby(["group", "type"], sort=False)[["n", "miss_departure", "miss_first", "miss_last", "over_departure", "over_first"]].mean().round(3).to_string())


if __name__ == "__main__": t0 = time.time(); dict(points=points, test=test, report=report)[[a for a in sys.argv[1:] if not a.startswith("--")][0]](); print(round(time.time() - t0), "s")

"""PROTOCOL.md, Extensions XXII: planned routes of a route planner (route_plan.py) instead of simulated errors.
python route_planner_test.py --inputs=L1 errors   R1, size of the errors             ->  results/route/errors.csv, pairs.csv
python route_planner_test.py --inputs=L1 dev      R2, five development types         ->  results/route/dev.csv
python route_planner_test.py --inputs=L1 seven    R3, seven types, measured errors   ->  results/route/seven.csv"""
import ast, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
OUT = "results/route/"; TYPES = ["Leaf_EV", "PHEV_1.4L", "PHEV_1.5L", "PHEV_1.8L", "PHEV_2.0L"]; METHODS = ["OQRNN", "CQRmix", "Constant 0.02, scaled", "Main"]; CASES = ["simulated", "planner in the test", "planner in training and test"]


def pairs():
    """usable trips: driven over planned distance (fd) and duration (ft)"""
    P = pd.read_csv(OUT + "plans.csv"); T = pd.read_parquet("data/trips.parquet"); T = T[T.source == "eVED"]; T["veh"], T["trip"] = T.vehicle_id.str[4:].astype(int), T.trip_id.astype(int); P = P.astype({"veh": int, "trip": int})
    D = T[["platform", "vehicle_id", "trip_id", "veh", "trip", "dist_km", "duration_min"]].merge(P, on=["veh", "trip"], how="left", validate="1:1"); assert D.why.notna().all()
    D["plan_km"], D["plan_min"] = D.plan_m / 1000, D.plan_s / 60; D["fd"], D["ft"] = D.dist_km / D.plan_km, D.duration_min / D.plan_min; return D


def errors():
    D = pairs(); U = D[D.why == "used"]; print(D.groupby("platform").why.value_counts().unstack(fill_value=0).to_string()); R = []
    def row(n, g):
        o = dict(group=n, trips=len(g), cars=g.vehicle_id.nunique())
        for k in ("fd", "ft"): l = np.log(g[k]); a, b = np.percentile(l, [16, 84]); m = np.log(g.groupby("vehicle_id")[k].median()[g.vehicle_id.value_counts() >= 20]); o |= {f"{k}_median": np.exp(np.median(l)), f"{k}_spread": (b - a) / 2, f"{k}_p5": np.exp(np.percentile(l, 5)), f"{k}_p95": np.exp(np.percentile(l, 95))} | {f"{k}_over{c}": (g[k] > c).mean() for c in (1.1, 1.2, 1.5)} | {f"{k}_cars": m.std() if len(m) > 2 else np.nan}
        R.append(o)
    row("all", U); [row(p, g) for p, g in U.groupby("platform")]; [row(n, U[(U.dist_km > a) & (U.dist_km <= b)]) for n, a, b in (("up to 5 km", 0, 5), ("5 to 20 km", 5, 20), ("above 20 km", 20, 1e9))]
    R = pd.DataFrame(R); R.to_csv(OUT + "errors.csv", index=False); U[["platform", "vehicle_id", "dist_km", "fd", "ft"]].to_csv(OUT + "pairs.csv", index=False); pd.set_option("display.width", 250); print(R.round(3).T.to_string())


def score(r, e, case, name, fd):
    import fleet_core as C, fleet_eval as V, after_certificate as L
    s = C.Rec(r); lim = C.limits(len(s.y)); f = fd[s.idx]; O = []
    for m in METHODS:
        b = s.method(e, lim, m); q = V.measures(s, *b, lim); miss = s.y > b[1]
        O.append(dict(case=case, type=name, seed=e, method=m, plan_over_driven=float(np.median(1 / fd)), mae=float(np.abs(s.o[e][:, 1] - s.y).mean())) | {k: q[k] for k in ("n", "first", "cert", "end", "lost", "lost_reduced", "cover", "miss", "over", "severe")} | {"later_miss": L.later(s, e, lim, m).get("later_miss", np.nan)} | {k: v for c in (1.2, 1.5) for k, v in ((f"n_over{c}", int((f > c).sum())), (f"miss_over{c}", float(miss[f > c].mean()) if (f > c).any() else np.nan))})
    return O


def dev(a):
    p, both = a; torch.set_num_threads(2); sys.argv = ["", "--inputs=L1", "dev", "clean"]; import final_test as F, clean_run as Q, rwth_test as W; E = F.E; T = E.T.copy(); D = pairs().set_index(["vehicle_id", "trip_id"]); D = D[D.why == "used"]; key = pd.MultiIndex.from_arrays([T.vehicle_id, T.trip_id.astype(str)]); D.index = pd.MultiIndex.from_arrays([D.index.get_level_values(0), D.index.get_level_values(1).astype(str)])
    G = D.reindex(key); has = G.plan_km.notna().to_numpy(); N = T.copy(); N.loc[has, "dist_km"], N.loc[has, "eta_min"] = G.plan_km.to_numpy()[has], G.plan_min.to_numpy()[has]; N["plan_speed"] = N.dist_km / (N.eta_min / 60); N["e_phys"] = E.physics_kwh(N)
    S = (N if both else T)[T.platform != p]; ok = has & (T.platform == p).to_numpy(); cfg = ast.literal_eval(json.load(open(f"results/ext_partial_L1/{p}.json"))["cfg"]); z = Q.oof(S, cfg); nets = [E._b3_train(S, s, *cfg[0])[:3] for s in range(3)]; O = []
    for case, X in ([(CASES[2], N)] if both else [(CASES[0], T), (CASES[1], N)]):
        X = X[ok].assign(fd=G.fd.to_numpy()[ok], ft=G.ft.to_numpy()[ok]); X["end_time"] = X.start_time + pd.to_timedelta(X.duration_min, unit="min"); X = X.sort_values("start_time", kind="stable").reset_index(drop=True)
        o, k = W.ended(X.start_time.to_numpy(), X.end_time.to_numpy()); k = np.minimum(k, np.arange(len(X))); e, d = X.batt_energy_kwh.abs().to_numpy(), X.dsoc.to_numpy() / 100; g = (d >= .03) & np.isfinite(e); c = lambda v: np.r_[0, np.cumsum(np.where(g, v, 0)[o])][k]; X["cap_kwh"] = (c(e) + E.M_CAP * float(np.median(E.cap.drop(p)))) / (c(d) + E.M_CAP); X["y_e"] = X.dsoc * X.cap_kwh / 100
        r = z | dict(y=X.dsoc.to_numpy(), km=X.dist_km.to_numpy(), plan=X.dist_km.to_numpy(), veh=X.vehicle_id.to_numpy().astype(str), start=X.start_time.to_numpy(), end=X.end_time.to_numpy()) | {f"o_{s}": W.online(*nets[s], X, *cfg[1]) for s in range(3)}
        for s in range(3): O += score(r, s, case, p, X.fd.to_numpy())
    print(p, "both" if both else "test only", len(X), "trips", flush=True); return O


def draw(i, car, km):
    """R3: pairs of errors of eVED trips for one of the seven types"""
    U = pd.read_csv(OUT + "pairs.csv"); g = np.random.default_rng(2126 + i); n = U.vehicle_id.value_counts(); cars = np.sort(n[n >= 20].index.to_numpy()); cl = lambda v: np.digitize(v, [5, 10]); U["c"] = cl(U.dist_km.to_numpy()); c = cl(km); fd, ft, own = np.ones(len(km)), np.ones(len(km)), 0
    for v in np.unique(car):
        w = g.choice(cars)
        for j in range(3):
            q = np.flatnonzero((car == v) & (c == j)); P = U[(U.vehicle_id == w) & (U.c == j)]; own += len(q) * (len(P) > 0); P = P if len(P) else U[U.c == j]; z = g.integers(0, len(P), len(q)); fd[q], ft[q] = P.fd.to_numpy()[z], P.ft.to_numpy()[z]
    return fd, ft


def seven(e):
    torch.set_num_threads(2); import route_errors as Z, fleet_core as C; E, online, CFG, X = Z.trips(); net = E._b3_train(E.T, e, *CFG[0])[:3]; O = []; raw = durations()
    for i, p in enumerate(Z.T7):
        x = X[p].copy(); fd, ft = draw(i, x.vehicle_id.to_numpy().astype(str), x.true_km.to_numpy()); x["dist_km"] = x.true_km / fd; x["eta_min"] = raw[p] / ft; x["plan_speed"] = x.dist_km / (x.eta_min / 60); x["e_phys"] = E.physics_kwh(x)
        r = C.load(p); r["plan"] = x.dist_km.to_numpy()
        for s in range(3): r[f"o_{s}"] = r[f"o_{e}"]
        r[f"o_{e}"] = online(*net, x, *CFG[1]); O += score(r, e, "measured planner errors", p, fd)
    return O


def durations():
    """recorded duration in minutes of the trips of the seven types, in the order of the saved records"""
    import route_errors as Z; D = {}
    for p in Z.T7: r = np.load(f"results/fleet/{p}.npz"); D[p] = (r["end"] - r["start"]) / np.timedelta64(1, "s") / 60
    return D


def show(D):
    pd.set_option("display.width", 250); print(D.replace(np.inf, np.nan).groupby(["case", "method"], sort=False)[["cover", "miss", "later_miss", "cert", "over", "severe", "lost", "mae"]].mean().round(3).to_string()); q = D[D.method == "Main"]
    print(q.groupby(["case", "type"], sort=False).agg(n=("n", "first"), first=("first", lambda v: "/".join(str(x) for x in v)), cover=("cover", "mean"), miss=("miss", "mean"), later_max=("later_miss", "max"), cert=("cert", "mean"), over=("over", "mean"), end=("end", "sum"), lost_reduced=("lost_reduced", "sum"), n12=("n_over1.2", "first"), miss12=("miss_over1.2", "mean"), n15=("n_over1.5", "first"), miss15=("miss_over1.5", "mean")).round(3).to_string())


if __name__ == "__main__":
    t0 = time.time(); a = sys.argv[-1]
    if a == "errors": errors()
    else:
        with ProcessPoolExecutor(4 if a == "dev" else 3) as ex: O = sum(ex.map(dev, [(p, b) for b in (False, True) for p in sorted(TYPES, key=lambda p: p != "PHEV_2.0L")]) if a == "dev" else ex.map(seven, range(3)), [])
        D = pd.DataFrame(O); D.to_csv(f"{OUT}{a}.csv", index=False); show(D)
    print(round(time.time() - t0), "s")

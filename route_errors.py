"""PROTOCOL.md, Extensions XXI, point 4: larger and one-sided errors of the planned route on the seven test types. The networks are trained as before; only the planner inputs of the test trips change.
python route_errors.py --inputs=L1   ->  results/robust/route.csv. Finished parts are kept in results/robust/route_parts/, so a stopped run goes on where it was."""
import os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
T7 = ["VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3", "Audi_e-tron", "Smart_ED", "iMiEV_iOn"]; OUT = "results/robust/"; METHODS = ["OQRNN", "CQRmix", "Constant 0.02, scaled", "Main"]
CASES = ["main", "random, large", "random, very large", "always 10 % short", "always 20 % short", "always 20 % long", "duration 30 % short", "detour on 10 % of trips", "detour on 20 % of trips", "20 % short from the middle on"]


def factors(case, i, car):
    """factors on the planned distance and duration of the article, one per trip. i: number of the type"""
    n = len(car); one = np.ones(n); g = np.random.default_rng(2026 + i); z = g.normal(size=(2, n)); u, inv = np.unique(car, return_inverse=True); bias = np.exp(g.normal(0, .10, len(u)))[inv]; off = g.random(n); more = lambda s, s0: np.sqrt(s * s - s0 * s0)
    if case == "main": return one, one
    if case.startswith("random"): d, t = (.15, .35) if case == "random, large" else (.30, .50); return np.exp(more(d, .05) * z[0]) * bias, np.exp(more(t, .20) * z[1]) * bias
    if case.startswith("always"): f = {"always 10 % short": .9, "always 20 % short": .8, "always 20 % long": 1.2}[case]; return f * one, f * one
    if case.startswith("duration"): return one, .7 * one
    if case.startswith("detour"): f = np.where(off < (.10 if "10 %" in case else .20), 1 / 1.5, 1.); return f, f
    f = np.where(np.arange(n) < n // 2, 1., .8); return f, f


def trips():
    import final_test as F, zoe_test as Z, tesla_test as TS, etron_test as A, rwth_test as R
    n = F.new_trips(); w = R.fleet(); X = {p: n[n.platform == p] for p in T7[:2]} | {"Renault_Zoe": Z.zoe(), "Tesla_Model_3": TS.tesla(), "Audi_e-tron": A.etron()} | {p: w[w.platform == p] for p in T7[5:]}; O = {}
    for p, x in X.items():
        x = x.sort_values("start_time", kind="stable").reset_index(drop=True); r = np.load(f"results/fleet/{p}.npz"); assert (x.dsoc.to_numpy() == r["y"]).all() and (x.dist_km.to_numpy() == r["plan"]).all() and (x.start_time.to_numpy() == r["start"]).all(), p; O[p] = x.assign(end_time=r["end"])
    return F.E, R.online, TS.CFG, O


def job(a):
    e, case = a; part = f"{OUT}route_parts/{CASES.index(case)}_{e}.csv"
    if os.path.exists(part): return part
    t0 = time.time(); torch.set_num_threads(2); E, online, CFG, X = trips(); import fleet_core as C, fleet_eval as V, after_certificate as L; net = E._b3_train(E.T, e, *CFG[0])[:3]; O = []
    for i, p in enumerate(T7):
        x = X[p].copy(); fd, ft = factors(case, i, x.vehicle_id.to_numpy().astype(str)); x["dist_km"] *= fd; x["eta_min"] *= ft; x["plan_speed"] = x.dist_km / (x.eta_min / 60); x["e_phys"] = E.physics_kwh(x); o = online(*net, x, *CFG[1]); r = C.load(p)
        diff = float(np.abs(o - r[f"o_{e}"]).max()) if case == "main" else np.nan; r[f"o_{e}"] = o; r["plan"] = x.dist_km.to_numpy(); s = C.Rec(r); lim = C.limits(len(s.y)); off = (fd < .7)[s.idx] if case.startswith("detour") else np.zeros(len(s.y), bool)
        for m in METHODS: b = s.method(e, lim, m); q = V.measures(s, *b, lim); O.append(dict(case=case, type=p, seed=e, method=m, forecast_difference=diff, plan_over_driven=float(np.median(x.dist_km / x.true_km)), mae=float(np.abs(o[:, 1] - r["y"]).mean())) | {k: q[k] for k in ("n", "first", "cert", "end", "lost", "lost_reduced", "cover", "miss", "over", "severe")} | ({"off": int(off.sum()), "miss_off": float((s.y > b[1])[off].mean()), "miss_on": float((s.y > b[1])[~off].mean()), "severe_off": float((s.y - b[1] > 5)[off].mean())} if off.any() else {}) | {"later_miss": L.later(s, e, lim, m).get("later_miss", np.nan)})
    pd.DataFrame(O).to_csv(part + ".tmp", index=False); os.replace(part + ".tmp", part); print(case, e, round(time.time() - t0), "s", flush=True); return part


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT + "route_parts", exist_ok=True)
    with ProcessPoolExecutor(4) as ex: D = pd.concat([pd.read_csv(f) for f in ex.map(job, [(e, c) for c in CASES for e in range(3)])], ignore_index=True)
    D.to_csv(OUT + "route.csv", index=False); print("largest difference of the repeated forecasts to the saved ones:", D.forecast_difference.max()); pd.set_option("display.width", 250); m = D.replace(np.inf, np.nan)
    print(m.groupby(["case", "method"], sort=False)[["cover", "miss", "later_miss", "cert", "over", "severe", "lost"]].mean().round(3).to_string()); q = D[D.method == "Main"]
    print(D[D.off > 0].groupby(["case", "method"], sort=False)[["miss_off", "miss_on", "severe_off"]].mean().round(3).to_string())
    print(q.groupby("case", sort=False).agg(first_max=("first", "max"), never=("first", lambda v: int(np.isinf(v).sum())), miss_max=("miss", "max"), later_max=("later_miss", "max"), end=("end", "sum"), lost_reduced=("lost_reduced", "sum")).round(3).to_string()); print(round(time.time() - t0), "s")

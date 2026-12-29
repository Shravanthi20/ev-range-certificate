"""PROTOCOL.md, Extensions XXI, point 6: trains everything again and compares the forecasts with the saved ones. Writes only a log; no result file is changed.
python repeat_check.py --inputs=L1 dev                                  out-of-fold scores and forecasts of the six development types, three seeds
python repeat_check.py --inputs=L1 audi --fleet-trips=<trips.parquet>   first Audi fleets of each size: forecasts, bounds and measures
python repeat_check.py --inputs=L1 leaf --fleet-trips=<trips.parquet>   first Leaf fleets of each size, four starts
The seven test types are the case "main" of route_errors.py."""
import sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd


def dev(p):
    sys.argv[2:] = ["dev", "clean"]; import clean_run as C; r = C.dev(p)[1]; q = np.load(f"results/clean/clean/{p}.npz"); return p, len(r["y"]), max(float(np.abs(q[k] - r[k]).max()) for k in ("y", "src_lo", "src_hi", "smed", "o_0", "o_1", "o_2"))


def scores(_):
    sys.argv[2:] = ["test", "clean"]; import clean_run as C; r = C.test("oof"); q = np.load("results/clean/clean/VW_ID3.npz"); return "training scores for the test types", len(r["smed"]), max(float(np.abs(q[k] - r[k]).max()) for k in r)


def fleet(a):
    kind, f, s, x, net, src, cfg = a
    if kind == "audi": import audi_fleet_test as M; O = M.job((f, s, x, net, src))
    else: import leaf_fleet_test as M; O = M.job((f, s, x, net, src, cfg))
    D = f"results/{kind}_fleets/"; o = O[3][2]; d = float(np.abs(o - np.load(f"{D}{f}.npz")[f"o_{s}"]).max()); T = pd.read_csv(D + "summary.csv"); T = T[(T.fleet == f) & (T.seed == s)].set_index("method"); N = pd.DataFrame(O[0]).set_index("method"); m = 0.
    for c in ("first", "cert", "cover", "miss", "over", "severe", "exposed", "lost", "breach"): u, v = N[c].astype(float), T.loc[N.index, c].astype(float); m = max(m, float(np.abs(u.replace(np.inf, -1) - v.replace(np.inf, -1)).max()))
    return f, s, len(x), d, m


if __name__ == "__main__":
    t0 = time.time(); kind = sys.argv[2]
    if kind == "dev":
        with ProcessPoolExecutor(1) as one, ProcessPoolExecutor(3) as ex: o = one.submit(scores, 0); R = list(ex.map(dev, ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"])) + [o.result()]
        for p, n, d in R: print(f"{p}: {n} trips, largest difference to the saved forecasts and scores {d:.3g}")
    else:
        if kind == "audi": import audi_fleet_test as M; X = M.fleets(); m = np.load("results/clean/clean/Tesla_Model_3.npz"); src = {k: m[k] for k in ("src_lo", "src_hi", "smed")}; cfg = None; pick = ["100-01", "100-10", "30-01", "30-02", "30-30", "10-01", "10-02", "10-60"]; jobs = range(3)
        else: import leaf_fleet_test as M; X = M.fleets(); q = np.load(M.SRC); src = {k: q[k] for k in ("src_lo", "src_hi", "smed")}; cfg = q["cfg"].tolist(); pick = [f for f in X if f.split("_")[0] in ("10-01", "10-20", "30-01", "100-02")]; jobs = [(s, cfg) for s in range(3)]
        with ProcessPoolExecutor(3) as ex: N = list(ex.map(M.train, jobs))
        with ProcessPoolExecutor(6) as ex: R = list(ex.map(fleet, [(kind, f, s, X[f], N[s], src, cfg) for f in pick for s in range(3)]))
        print(kind, len(R), "runs of", len(pick), "records,", sum(len(X[f]) for f in pick), "trips: largest difference of the forecasts", max(r[3] for r in R), "| of the measures of all methods", max(r[4] for r in R))
    print(round(time.time() - t0), "s")

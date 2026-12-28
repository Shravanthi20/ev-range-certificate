"""PROTOCOL.md, Extensions XX: reserve at the same share of certified trips, and what happened on the trips after the first certificate. Uses the saved forecasts; nothing is trained.
python after_certificate.py --inputs=L1   ->  results/after/{runs,intervals,same_proof}.csv"""
import glob, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import certificate as K, fleet_core as F, fleet_eval as V, fleet_boot as B
METHODS = ["Main", "Constant 0.02, scaled", "CQRmix", "OQRNN"]; OUT = "results/after/"; FLEETS = {"audi": "results/audi_fleets/", "leaf": "results/leaf_fleets/"}; DRAWS = 1000


def later(x, e, lim, m):
    """trips that start after the end of the trip with the first certificate"""
    lo, hi, lev = x.method(e, lim, m); first = F.follow(x.y, hi, x.order, x.k, lev, lim)[1]; d = dict(first=first or np.inf, miss=(x.y > hi).mean(), over=np.maximum(hi - x.y, 0).mean())
    if not first: return d | dict(later=0)
    q = np.flatnonzero(x.k >= first); z = x.y[q] > hi[q]; c = hi[q] < K.CAP; n = len(q)
    return d | dict(later=n) | (dict(later_miss=z.mean(), later_100=z[:100].mean(), later_limit=float(K.upper_bound(np.array([(z & c).sum()]), np.array([c.sum()]))[0])) if n else {})


def job(a):
    data, f, path = a; r = dict(np.load(path)); x = F.Rec(r); lim = F.limits(len(x.y)); return [dict(data=data, record=f, seed=e, method=m) | later(x, e, lim, m) for e in range(3) for m in METHODS]


def draws(a):
    """intervals of the seven types: the draws of fleet_boot.py, first certificate computed again"""
    p, b0, b1 = a; r = F.load(p); lim = F.limits(5 * len(r["y"]) if p in B.CARS else 3 * len(r["y"])); O = []
    for b in range(b0, b1):
        x = B.draw(r, p, np.random.default_rng([16, V.ALL.index(p), b]))
        if p in B.ONE: x.order = x.k = np.arange(len(x.y))
        O.append(dict(type=p, draw=b, later_miss=np.nanmean([later(x, e, lim, "Main").get("later_miss", np.nan) for e in range(3)])))
    return O


def interval(x, g): v = x[g.integers(0, len(x), (10000, len(x)))].mean(1) if len(x) > 4 else [np.nan]; return np.percentile(v, 2.5), np.percentile(v, 97.5)


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); J = [("types", p, f"results/fleet/{p}.npz") for p in V.T7]
    for d, D in FLEETS.items(): J += [(d, os.path.basename(f)[:-4], f) for f in sorted(glob.glob(D + "[0-9]*.npz")) if not f.endswith(("_rises.npz", "_slow.npz"))]
    with ProcessPoolExecutor(7) as ex:
        R = pd.DataFrame(sum(ex.map(job, J, chunksize=2), [])); W = pd.DataFrame(sum(ex.map(draws, [(p, b, min(b + 25, DRAWS)) for b in range(0, DRAWS, 25) for p in V.T7]), []))
    R["size"] = [int(f.split("-")[0]) if d != "types" else 0 for d, f in zip(R.data, R.record)]; R["unit"] = [f.split("_")[0] if d == "leaf" else f for d, f in zip(R.data, R.record)]; R.to_csv(OUT + "runs.csv", index=False)
    # the same first certificate, miss rate and reserve as in the saved results of the article
    for d, D, k in (("types", "results/fleet/", "type"), ("audi", FLEETS["audi"], "fleet"), ("leaf", FLEETS["leaf"], "fleet")):
        s = pd.read_csv(D + "summary.csv").rename(columns={k: "record"}).set_index(["record", "seed", "method"]); q = R[R.data == d].set_index(["record", "seed", "method"]); s = s.loc[q.index]; print(d, "runs", len(q), "| largest difference to the saved results:", max(float(np.nanmax(np.abs(np.where(np.isfinite(q[c]) | np.isfinite(s[c]), q[c].replace(np.inf, 0) - s[c].replace(np.inf, 0), 0)))) for c in ("first", "miss", "over")))
    g = np.random.default_rng(0); O = []; U = R.groupby(["data", "size", "method", "unit"])[["later", "later_miss", "later_100", "later_limit"]].mean().reset_index()
    for (d, n, m), e in U.groupby(["data", "size", "method"]):
        for u, z in (e.groupby("unit") if d == "types" else [("all", e)]):
            r = R[(R.data == d) & (R["size"] == n) & (R.method == m) & ((R.unit == u) | (u == "all"))]; w = r[r.later > 0]; v = z.later_miss.dropna().to_numpy()
            lo, hi = np.percentile(W[W.type == u].later_miss.dropna(), [2.5, 97.5]) if d == "types" and m == "Main" else interval(v, g) if d != "types" and len(v) else (np.nan, np.nan)
            O.append(dict(data=d, size=n, unit=u, method=m, runs=len(r), without=len(r) - len(w), later=r.later.mean(), later_min=r.later.min(), later_max=r.later.max(), miss=v.mean() if len(v) else np.nan, lo=lo, hi=hi, miss_max=w.later_miss.max(), miss_100=z.later_100.mean(), limit=w.later_limit.mean(), limit_max=w.later_limit.max(), above=(w.later_miss > .10).mean(), open=(w.later_limit >= .10).mean()))
    O = pd.DataFrame(O); O.to_csv(OUT + "intervals.csv", index=False)
    # reserve at the same share of certified trips
    P = []; b = pd.read_csv("results/fleet/boot.csv"); c = pd.read_csv("results/fleet/curve.csv"); c = c[c.scaled == 1].groupby(["type", "level"])[["over", "miss"]].mean()
    for p in V.T7: q = b[(b.type == p) & (b.draw >= 0)].saved; r = b[(b.type == p) & (b.draw < 0)].iloc[0]; k = c.loc[p].sort_values("over"); P.append(dict(data="types", size=0, unit=p, saved=r.saved, lo=np.percentile(q, 2.5), hi=np.percentile(q, 97.5), miss=r["miss|Main"], miss_constant=np.interp(r.const_need, k.over, k.miss)))
    for d, D in FLEETS.items():
        M = pd.read_csv(D + "summary.csv"); M = M[M.method == "Main"].groupby("fleet")[["over", "miss"]].mean(); c = pd.read_csv(D + "curve.csv").groupby(["fleet", "level"])[["over", "miss"]].mean(); L = pd.read_csv(D + "fleets.csv").set_index("fleet"); r = []
        for f in L.index: k = c.loc[f].sort_values("over"); r.append(dict(size=L["size"][f], unit=f.split("_")[0], saved=1 - M.over[f] / L.need[f], miss=M.miss[f], miss_constant=np.interp(L.need[f], k.over, k.miss)))
        r = pd.DataFrame(r).groupby(["size", "unit"]).mean().reset_index()
        for n, e in r.groupby("size"): lo, hi = interval(e.saved.to_numpy(), g); P.append(dict(data=d, size=n, unit="all", saved=e.saved.mean(), lo=lo, hi=hi, miss=e.miss.mean(), miss_constant=e.miss_constant.mean()))
    P = pd.DataFrame(P); P.to_csv(OUT + "same_proof.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    print("\nreserve at the same share of certified trips"); print(P.round(4).to_string(index=False)); print("\ntrips after the first certificate"); print(O.round(4).to_string(index=False)); print(round(time.time() - t0), "s")

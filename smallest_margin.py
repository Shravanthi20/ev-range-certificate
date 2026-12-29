"""PROTOCOL.md, Extensions XXIII, points 1 and 2: a simplified form of the smallest certified margin (Trakas et al., arXiv:2610.23746; without their check for a later rise of the risk, whose constants are not known here) against the earned margin, and the certificate that counts every open trip as a miss.
python smallest_margin.py --inputs=L1   ->  results/margin/{runs,curve}.csv (saved forecasts; nothing is trained)"""
import glob, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import fleet_core as F, fleet_eval as V, after_certificate as L
GRID = F.LEV[F.LEV >= .02]; OUT = "results/margin/"; NAMES = {True: "Smallest margin, kept", False: "Smallest margin, current"}


def smallest(x, e, lim, kept):
    """bounds with the highest level that is certified by the trips that have ended, for the type and for the distance group of the trip"""
    n = len(x.y); H = []; ok = np.ones((len(GRID), n), bool)
    for j, l in enumerate(GRID):
        lo, hi, _ = x.go(e, lim, 1, 1, 0, (l, 0, 0)); H.append(hi); c = hi < F.CAP; bad = (x.y > hi) & c
        for g in (None, 0, 1):
            w = np.ones(n, bool) if g is None else x.grp == g; o = x.order; S, T = np.cumsum((bad & w)[o]), np.cumsum((c & w)[o]); v = (T > 0) & (lim[np.maximum(T - 1, 0)] >= S); v = np.maximum.accumulate(v) if kept else v; v = np.r_[False, v][x.k]; ok[j] &= v | ~w
    j = np.where(ok.any(0), len(GRID) - 1 - ok[::-1].argmax(0), 0); return lo, np.array(H)[j, np.arange(n)], GRID[j]


def strict(x, hi, lev, lim):
    """certificate with every open trip counted as a miss, after each arrival and after each departure"""
    n = len(x.y); c = hi < F.CAP; o = x.order; S = np.r_[0, np.cumsum(((x.y > hi) & c)[o])]; T = np.r_[0, np.cumsum(c[o])]; left = np.r_[0, np.cumsum(c)]
    good = lambda s, t: (t > 0) & (lim[np.maximum(t - 1, 0)] >= s)
    k = x.k; m = left[1:] - T[k]; dep = good(S[k] + m, T[k] + m)                # the departing trip is one of the m
    gone = np.searchsorted(k, np.arange(n), side="right"); m2 = left[gone] - T[1:]; arr = good(S[1:] + m2, T[1:] + m2); assert (m2 >= 0).all() and (m >= 0).all()
    return dict(strict_departures=dep.mean(), strict_arrivals=arr.mean(), strict_first=arr.argmax() + 1 if arr.any() else np.inf, breach=int((~dep & (lev > .02 + 1e-12)).sum()), released=int((lev > .02 + 1e-12).sum()))


def job(a):
    data, name, path = a; x = F.Rec(dict(np.load(path))); lim = F.limits(len(x.y) + 5); R, C = [], []; keys = ("n", "first", "cert", "end", "lost", "lost_reduced", "exposed", "cover", "miss", "over", "severe", "level")
    for e in range(3):
        B = {m: x.method(e, lim, m) for m in ("CQRmix", "Constant 0.02, scaled", "Main")} | {NAMES[v]: smallest(x, e, lim, v) for v in (True, False)}; assert (np.diff(x.k) >= 0).all()
        for m, (lo, hi, lev) in B.items():
            q = V.measures(x, lo, hi, lev, lim); d = {k: q[k] for k in keys} | strict(x, hi, lev if m != "CQRmix" else np.full(len(hi), .02), lim); f = q["first"]
            if np.isfinite(f): w = x.k >= f; d["later_miss"] = (x.y > hi)[w].mean() if w.any() else np.nan
            R.append(dict(data=data, record=name, seed=e, method=m) | d)
        for l in F.LEV: _, hi, lev = x.go(e, lim, 1, 1, 0, (l, 0, 0)); c = F.follow(x.y, hi, x.order, x.k, lev, lim)[0]; C.append(dict(data=data, record=name, seed=e, level=l, over=np.maximum(hi - x.y, 0).mean(), cert=c.mean(), miss=(x.y > hi).mean()))
    return R, C


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); J = [("types", p, f"results/fleet/{p}.npz") for p in V.T7]
    for d, D in L.FLEETS.items(): J += [(d, os.path.basename(f)[:-4], f) for f in sorted(glob.glob(D + "[0-9]*.npz")) if not f.endswith(("_rises.npz", "_slow.npz"))]
    with ProcessPoolExecutor(6) as ex: A = list(ex.map(job, J, chunksize=2))
    R, C = pd.DataFrame(sum((a[0] for a in A), [])), pd.DataFrame(sum((a[1] for a in A), []))
    for d in (R, C): d["size"] = [int(f.split("-")[0]) if t != "types" else 0 for t, f in zip(d.data, d.record)]; d["unit"] = [f.split("_")[0] if t == "leaf" else f for t, f in zip(d.data, d.record)]
    k = C.groupby(["data", "record", "level"])[["over", "cert", "miss"]].mean().reset_index(); G = {}
    for (d, r), q in k.groupby(["data", "record"]): G[d, r] = q
    m = R.groupby(["data", "size", "unit", "record", "method"])[["over", "cert"]].mean().reset_index(); z = [V.constant(G[r.data, r.record], r.over, r.cert) for r in m.itertuples()]; m["gain"] = m.cert - [q["cert_same_reserve"] for q in z]; m["saved"] = [1 - r.over / q["need"] if q["reached"] else np.nan for r, q in zip(m.itertuples(), z)]
    R = R.merge(m[["data", "record", "method", "gain", "saved"]], on=["data", "record", "method"]); R.to_csv(OUT + "runs.csv", index=False); C.to_csv(OUT + "curve.csv", index=False)
    for d, D, key in (("types", "results/fleet/", "type"), ("audi", L.FLEETS["audi"], "fleet"), ("leaf", L.FLEETS["leaf"], "fleet")): s = pd.read_csv(D + "summary.csv").rename(columns={key: "record"}).set_index(["record", "seed", "method"]); q = R[(R.data == d) & R.method.isin(["Main", "CQRmix"])].set_index(["record", "seed", "method"]); s = s.loc[q.index]; print(d, "largest difference to the saved results", max(float((q[c] - s[c]).abs().max()) for c in ("cert", "miss", "over")))
    pd.set_option("display.width", 260); U = R.replace(np.inf, np.nan).groupby(["data", "size", "unit", "method"]).mean(numeric_only=True).reset_index(); o = ["Main", *NAMES.values(), "Constant 0.02, scaled", "CQRmix"]
    print(U.groupby(["data", "size", "method"])[["first", "cert", "miss", "later_miss", "over", "gain", "saved", "lost", "lost_reduced", "exposed", "severe", "strict_departures", "strict_arrivals", "strict_first"]].mean().round(3).to_string()); print(U[U.data == "types"].pivot(index="unit", columns="method", values=["cert", "miss", "over", "later_miss"]).round(3)[["cert", "miss", "over", "later_miss"]].to_string())
    print("Main: departures with released reserve", R[R.method == "Main"].released.sum(), "without the stricter certificate", R[R.method == "Main"].breach.sum()); g = np.random.default_rng(0)
    for v in NAMES.values():
        for (d, n), q in U.groupby(["data", "size"]):
            a = q[q.method == "Main"].set_index("unit"); b = q[q.method == v].set_index("unit").loc[a.index]; f = lambda c: (a[c] - b[c]).to_numpy(); i = g.integers(0, len(a), (10000, len(a)))
            print(v, d, n, len(a), "| earned minus this rule:", "; ".join(f"{c} {f(c).mean():+.4f} ({np.percentile(f(c)[i].mean(1), 2.5):+.4f} to {np.percentile(f(c)[i].mean(1), 97.5):+.4f})" for c in ("cert", "miss", "over", "lost", "gain")), "| later misses above 10 %: earned", int((R[(R.data == d) & (R["size"] == n) & (R.method == "Main")].later_miss > .1).sum()), "this", int((R[(R.data == d) & (R["size"] == n) & (R.method == v)].later_miss > .1).sum()))
    print(round(time.time() - t0), "s")

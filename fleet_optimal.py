"""PROTOCOL.md, Extensions XVI, F5: the best possible rule for the level, by dynamic programming over trips T and misses S, one trip at a time.
A level a has the miss probability and the mean unused reserve that its quantile has on the out-of-fold scores of the training vehicles.
python fleet_optimal.py --inputs=L1   ->  results/fleet/optimal.csv, optimal_curve.csv"""
import time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, numba as nb
import earned as Q, fleet_core as F, fleet_eval as V


@nb.njit(cache=True)
def solve(N, SM, lim, p, r, price, rule):
    """Expected certified share and reserve per trip over N trips. rule < 0: best choice for this price; rule = -2 the ramp; rule >= 0 constant level with this index. The ramp needs p, r as functions of the spare misses: rows len(p)-5.. hold h = 0..4."""
    c1 = np.zeros(SM + 2); r1 = np.zeros(SM + 2); nl = len(p) - 5
    for t in range(N - 1, -1, -1):
        c0 = np.zeros(SM + 2); r0 = np.zeros(SM + 2)
        for s in range(min(t, SM) + 1):
            ok0 = 1. if lim[t] >= s else 0.; ok1 = 1. if lim[t] >= s + 1 else 0.; best = -1e18
            if rule >= 0: a, b = rule, rule + 1
            elif rule == -2: h = max(lim[t] - s, 0); a = nl + min(h, 4); b = a + 1
            else: a, b = 0, nl
            for i in range(a, b):
                c = (1 - p[i]) * (ok0 + c1[s]) + p[i] * (ok1 + c1[s + 1]); z = (1 - p[i]) * r1[s] + p[i] * r1[s + 1] + r[i]
                if c - price * z > best: best = c - price * z; c0[s] = c; r0[s] = z
        c0[SM + 1] = c0[SM]; r0[SM + 1] = r0[SM]; c1, r1 = c0, r0
    return c1[0] / N, r1[0] / N


def job(p):
    r = F.load(p); src = r["src_hi"]; N = len(r["y"]); lim = F.limits(N); SM = min(N, int(.16 * N + 8 * np.sqrt(N) + 20)); lv = np.r_[F.LEV, .02 + .06 * np.arange(5) / 4]; q = np.array([Q.quantile(src, Q.M0, np.zeros(0), 1 - a, True) for a in lv]); pr = np.array([(src > v).mean() for v in q]); rs = np.array([np.maximum(v - src, 0).mean() for v in q])
    ramp = solve(N, SM, lim, pr, rs, 0., -2); con = np.array([solve(N, SM, lim, pr, rs, 0., i) for i in range(len(F.LEV))]); price = np.r_[0, np.geomspace(1e-4, 30, 60) / rs.mean()]; opt = np.unique(np.array([solve(N, SM, lim, pr, rs, z, -1) for z in price]), axis=0); o = opt[np.argsort(opt[:, 1])]; k = con[np.argsort(con[:, 1])]
    d = dict(type=p, trips=N, ramp_cert=ramp[0], ramp_reserve=ramp[1], best_cert=np.interp(ramp[1], o[:, 1], o[:, 0]), best_reserve=np.interp(ramp[0], o[:, 0], o[:, 1]), const_cert=np.interp(ramp[1], k[:, 1], k[:, 0])); d["saved"] = 1 - d["best_reserve"] / d["ramp_reserve"]
    return d, [dict(type=p, rule="best", cert=a, reserve=b) for a, b in o] + [dict(type=p, rule="constant", cert=a, reserve=b) for a, b in con] + [dict(type=p, rule="ramp", cert=ramp[0], reserve=ramp[1])]


if __name__ == "__main__":
    t0 = time.time(); solve(5, 5, np.zeros(6, np.int64), np.full(20, .1), np.ones(20), .1, -1)
    with ProcessPoolExecutor(3) as ex: A = list(ex.map(job, sorted(V.ALL, key=lambda p: p != "Smart_ED")))
    D = pd.DataFrame([a[0] for a in A]).set_index("type").loc[V.ALL].reset_index(); D.to_csv(V.OUT + "optimal.csv", index=False); pd.DataFrame(sum((a[1] for a in A), [])).to_csv(V.OUT + "optimal_curve.csv", index=False); print(D.round(3).to_string()); print(round(time.time() - t0), "s")

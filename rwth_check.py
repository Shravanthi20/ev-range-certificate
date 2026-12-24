"""Second implementation of the main numbers of E38, written from the formulas of the paper only (no import of the project code). python rwth_check.py"""
import math, bisect, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
GRID = [i / 20 for i in range(1, 20)]; TAU, L = .10, 1 / .05
def K(S, T): return sum(math.exp(S * math.log(1 - b) - T * math.log(1 - b * TAU)) for b in GRID) / 19
def spare(S, T):                                             # most misses on the next trip that keep the certificate; 4 are enough for the highest level
    j = -1
    while j < 4 and K(S + j + 1, T + 1) >= L: j += 1
    return j
def quantile(src, new, level):
    v = np.concatenate([src, new]); w = np.concatenate([np.full(len(src), 20 / len(src)), np.ones(len(new))]); o = np.argsort(v, kind="stable"); c = np.cumsum(w[o]) / w.sum(); return v[o][np.searchsorted(c, level - 1e-12)]


def job(a):
    p, s, name = a; r = np.load(f"results/rwth_test/{p}.npz"); y, o = r["y"], r[f"o_{s}"]; n = len(y); A, B = r["start"], r["end"]; long = r["km"] > 20
    if name == "OQRNN": lo, hi = np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100)
    else:
        sc = (lambda m: np.sqrt(2 + np.maximum(m, 0))) if name == "Extension" else (lambda m: np.ones(len(m))); src = r["src_hi"] / sc(r["smed"]); st = sc(o[:, 1]); hi = np.zeros(n); lo = None; G = {}; new = []; wait = []   # wait: trips on the road, sorted by the end
        for t in range(n):
            while wait and wait[0][0] <= A[t]:                      # results that arrived before this departure
                _, j = wait.pop(0); new.append((y[j] - o[j, 2]) / st[j])
                if hi[j] < 99.999:
                    for g in (["all"] if name != "Own certificate" else [r["veh"][j]]) + ([bool(r["plan"][j] > 20)] if name == "Extension" else []): c = G.setdefault(g, [0, 0]); c[0] += y[j] > hi[j]; c[1] += 1
            keys = (["all"] if name != "Own certificate" else [r["veh"][t]]) + ([bool(r["plan"][t] > 20)] if name == "Extension" else []); h = min(spare(*G.get(g, (0, 0))) for g in keys); a = .02 if name == "Constant 0.02" else .02 + .06 * min(max(h, 0) / 4, 1)
            hi[t] = min(max(o[t, 2] + st[t] * quantile(src, np.array(new[-200:]), 1 - a), -10), 100); bisect.insort(wait, (B[t], t))
    S = T = 0; cert = []
    for j in np.argsort(B, kind="stable"):
        if hi[j] < 99.999: S += y[j] > hi[j]; T += 1
        cert.append(K(S, T) >= L)
    cert = np.array(cert); return dict(platform=p, seed=s, method=name, first=cert.argmax() + 1 if cert.any() else np.inf, cert=cert.mean(), miss=(y > hi).mean(), over=np.maximum(hi - y, 0).mean(), miss20=(y > hi)[long].mean(), cover=((y >= lo) & (y <= hi)).mean() if lo is not None else np.nan)


if __name__ == "__main__":
    with ProcessPoolExecutor(6) as X: o = pd.DataFrame(X.map(job, [(p, s, m) for p in ("Smart_ED", "iMiEV_iOn") for m in ("Earned", "Extension", "Constant 0.02", "Own certificate", "OQRNN") for s in range(3)]))
    a = pd.read_csv("results/rwth_test/summary.csv"); m = o.merge(a, on=["platform", "seed", "method"], suffixes=("", "_p")); assert len(m) == len(o); print(o.groupby(["platform", "method"]).mean(numeric_only=True).drop(columns=["seed", "first"]).round(4).to_string())
    print("largest difference to the program:", {c: float(np.nanmax(np.abs(m[c].replace(np.inf, np.nan) - m[c + "_p"].replace(np.inf, np.nan)))) for c in ("first", "cert", "miss", "over", "cover")}, "never certified in both:", bool((np.isinf(m["first"]) == np.isinf(m.first_p)).all()))

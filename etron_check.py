"""Second implementation of the main numbers of E36, written from the formulas of the paper only (no import of the project code). python etron_check.py"""
import math, numpy as np, pandas as pd
r = np.load("results/etron_test/Audi_e-tron.npz"); y = r["y"]; n = len(y); GRID = [i / 20 for i in range(1, 20)]; TAU, L = .10, 1 / .05
def K(S, T): return sum(math.exp(S * math.log(1 - b) - T * math.log(1 - b * TAU)) for b in GRID) / 19
def spare(S, T):                                             # most misses on the next trip that keep the certificate
    j = -1
    while j < 60 and K(S + j + 1, T + 1) >= L: j += 1
    return j
def quantile(src, new, level):                              # source scores: total weight 20; last 200 new scores: weight 1 each; no mass at infinity
    v = np.concatenate([src, new]); w = np.concatenate([np.full(len(src), 20 / len(src)), np.ones(len(new))]); o = np.argsort(v, kind="stable"); c = np.cumsum(w[o]) / w.sum(); return v[o][np.searchsorted(c, level - 1e-12)]
out = []
for s in range(3):
    o = r[f"o_{s}"]; base = np.clip(o[:, 2], -10, 100)
    for name in ("Earned", "Constant 0.02", "Extension"):
        S = T = 0; G = {0: [0, 0], 1: [0, 0]}; hi = np.zeros(n); cert = np.zeros(n, bool); sc = lambda m: np.sqrt(2 + np.maximum(m, 0)) if name == "Extension" else np.ones_like(np.atleast_1d(m), float); src = r["src_hi"] / sc(r["smed"]); st = np.broadcast_to(sc(o[:, 1]), n); new = []
        for t in range(n):
            g = int(r["plan"][t] > 20); h = spare(S, T); h = min(h, spare(*G[g])) if name == "Extension" else h; a = .02 if name == "Constant 0.02" else .02 + .06 * min(max(h, 0) / 4, 1)
            hi[t] = min(max(o[t, 2] + st[t] * quantile(src, np.array(new[-200:]), 1 - a), -10), 100); m = int(y[t] > hi[t]); c = int(hi[t] < 99.999); T += c; S += m * c; G[g][0] += m * c; G[g][1] += c; cert[t] = K(S, T) >= L; new.append((y[t] - o[t, 2]) / st[t])
        k = r["km"] > 20; out.append(dict(seed=s, method=name, first=cert.argmax() + 1 if cert.any() else np.inf, cert=cert.mean(), miss=(y > hi).mean(), over=np.maximum(hi - y, 0).mean(), miss20=(y > hi)[k].mean()))
    out.append(dict(seed=s, method="OQRNN", cover=((y >= np.clip(o[:, 0], -10, 100)) & (y <= base)).mean(), miss=(y > base).mean(), over=np.maximum(base - y, 0).mean()))
o = pd.DataFrame(out); a = pd.read_csv("results/etron_test/summary.csv"); m = o.merge(a, on=["seed", "method"], suffixes=("", "_p")); print(o.groupby("method").mean().round(4).to_string())
print("largest difference to the program:", {c: float(np.nanmax(np.abs(m[c].replace(np.inf, np.nan) - m[c + "_p"].replace(np.inf, np.nan)))) for c in ("first", "cert", "miss", "over", "cover")})

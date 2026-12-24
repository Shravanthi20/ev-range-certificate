"""Earned margin against the main baseline (online QRNN of Zhu et al. 2025, our re-implementation), same forecasts.
Descriptive comparison, computed after both final tests. Block bootstrap over vehicle-weeks. python baseline_compare.py"""
import sys; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, experiment as E
import certificate as K, earned as Q
from earned_eval import SET

g = K.load("L1"); PL = g["PL"]; D = E.T


def data(p):
    if p in PL:
        r = g["RAW"][p]; t = D[D.platform == p].sort_values("start_time").start_time.to_numpy(); assert len(t) == len(r["y"])
        assert np.allclose(D[D.platform == p].sort_values("start_time").dsoc.to_numpy(), r["y"])
    else: r = dict(np.load(f"results/{'zoe_test' if 'Zoe' in p else 'final_test'}/{p}.npz")); t = r["t"]
    v = r["veh"] if "veh" in r else np.zeros(len(r["y"]), int)
    return r, pd.Series(v).astype(str).to_numpy() + pd.to_datetime(pd.Series(t)).dt.strftime("_%G%V").to_numpy()


def trips(p):
    r, b = data(p); y = r["y"]; H = Q.spare_table(len(y)); A = {"base": [], "ours": []}; S = []
    for s in range(3):
        o = r[f"o_{s}"]; lo, hi = np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100)
        X = {"base": (lo, hi), "ours": (g["calib"](o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])[0], Q.earned(o[:, 2], y, r["src_hi"], H, **SET)[0])}
        for m, (l, h) in X.items():
            c = (y >= l) & (y <= h); q = Q.stats(y, h); A[m].append(np.c_[c, y > h, y - h > 5, np.maximum(h - y, 0)])
            S.append(dict(platform=p, seed=s, method=m, cover=c.mean(), first20=c[:20].mean(), miss=q["miss"], severe=q["sev"], over=q["over"], cert=q["cert_share"], certified=np.isfinite(q["first"]), alarm=q["alarm"], mae=np.abs(y - o[:, 1]).mean()))
    return np.mean(A["ours"], 0) - np.mean(A["base"], 0), b, S


def boot(T, n=2000):
    rng = np.random.default_rng(0); R = np.zeros((n, 4))
    for d, b in T:
        u, inv = np.unique(b, return_inverse=True); s = np.stack([np.bincount(inv, d[:, j]) for j in range(4)], 1); c = np.bincount(inv)
        for i in range(n): k = rng.integers(0, len(u), len(u)); R[i] += s[k].sum(0) / c[k].sum() / len(T)
    m = np.mean([d.mean(0) for d, _ in T], 0); return " | ".join(f"{k} {a:+.3f} [{x:+.3f}, {z:+.3f}]" for k, a, x, z in zip(("coverage", "miss", "severe", "over (pp)"), m, *np.percentile(R, [2.5, 97.5], 0)))


rows = []; dev = []
for p in PL: d, b, s = trips(p); rows += s; dev.append((d, b))
print("Development:", boot(dev))
for p in ("VW_ID3", "CUPRA_Born", "Renault_Zoe"): d, b, s = trips(p); rows += s; print(p, len(np.unique(b)), "blocks:", boot([(d, b)]))
d = pd.DataFrame(rows); d["group"] = d.platform.where(~d.platform.isin(PL), "Development")
a = d.groupby(["group", "platform", "method"]).mean(numeric_only=True).groupby(["group", "method"]).mean().drop(columns=["seed", "certified", "alarm"])
a["certified"] = d.groupby(["group", "method"]).certified.sum(); a["alarms"] = d.groupby(["group", "method"]).alarm.sum()
print(a.round(3).to_string()); a.to_csv("results/baseline_compare.csv")

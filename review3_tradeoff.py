"""Extensions XI, S5: methods at matched miss rate and matched unused reserve against constant levels 0.01-0.15; Pareto front; corrected-data intervals."""
import numpy as np, pandas as pd
R = pd.read_csv("results/clean/methods.csv"); C = pd.read_csv("results/clean/curve.csv"); R = R[R.L == -10]; TEST = ["VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3"]; O = []
for k in ("raw", "clean"):
    for p in R.platform.unique():
        c = C[(C.kind == k) & (C.platform == p)].groupby("level")[["over", "cert", "miss"]].mean().sort_index(); f = c.sort_values("over"); h = c.sort_values("miss"); m = R[(R.kind == k) & (R.platform == p)].groupby("method")[["over", "cert", "miss", "cover"]].mean()
        pts = pd.concat([m[["over", "cert", "miss"]], c.loc[.01:.10].rename(index=lambda x: f"c{x:g}")])
        for n, q in m.iterrows():
            i = np.flatnonzero(f.cert.to_numpy() >= q.cert); need = np.nan
            if len(i) and i[0] > 0: a, b = f.iloc[i[0] - 1], f.iloc[i[0]]; need = a.over + (q.cert - a.cert) / (b.cert - a.cert) * (b.over - a.over)
            ok = lambda v, s: not ((pts.over <= q.over + 1e-9) & (s * pts[v] >= s * q[v] - 1e-9) & ((pts.over < q.over - 1e-9) | (s * pts[v] > s * q[v] + 1e-9))).any()
            O.append(dict(kind=k, platform=p, method=n, over=q.over, miss=q.miss, cert=q.cert, const_over_same_miss=np.interp(q.miss, h.miss, h.over), const_miss_same_over=np.interp(q.over, f.over, f.miss), const_cert_same_over=np.interp(q.over, f.over, f.cert), const_over_same_cert=need, front_miss=ok("miss", -1), front_cert=ok("cert", 1)))
d = pd.DataFrame(O); d.to_csv("results/clean/tradeoff.csv", index=False)
if __name__ == "__main__":
    print(d[d.platform.isin(TEST)].round(3).to_string()); z = d[~d.platform.isin(TEST)]; print(z.groupby(["kind", "method"]).mean(numeric_only=True).round(3).to_string())
    x = pd.read_csv("results/clean/distance_ci.csv"); x["cv"] = x.apply(lambda r: f"{r.cover:.3f} [{r.cover_lo:.3f},{r.cover_hi:.3f}]", axis=1); x["ms"] = x.apply(lambda r: f"{r.miss:.3f} [{r.miss_lo:.3f},{r.miss_hi:.3f}]", axis=1); x = x[x.method.isin(["Earned", "Extension", "OQRNN"])]
    for k in ("raw", "clean"): print(k); print(x[x.kind == k].set_index(["platform", "bin", "n", "method"])[["cv", "ms"]].unstack().to_string())
    q = R[(R.kind == "clean") & R.platform.isin(TEST)]; print(q.groupby(["platform", "method"]).agg(lf=("long_first", lambda v: "/".join(str(i) for i in v)), lc=("long_cert", "mean")).query("lc>0").to_string())

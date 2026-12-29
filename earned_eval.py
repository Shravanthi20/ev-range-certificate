"""Extensions VII, E31: earned margin at its fixed setting against TCQR, fixed levels and anytimeCP-Run (Fang 2026). L0-L2, old platforms."""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import certificate as K, earned as Q
import events
SET = dict(a_min=.02, a_max=.08, need=4)


def margin(kind, N, V, d=K.DELTA):
    L = np.log(5.19 / d); l = lambda v: max(np.log(np.log(2 * v)), 0) if np.log(2 * v) > 0 else 0
    if kind == "stitched": v = max(V, 1); return 1.7 * np.sqrt(v * (l(v) + .72 * L)) + 3.4 * l(v) + 2.45 * L
    if kind == "hoeffding": v = max(N / 4, 1); return 1.7 * np.sqrt(v * (l(v) + .72 * L))
    r = 1.0; return np.sqrt(2 * (N / 4 + r) * np.log((N / 4 + r) ** .5 / (2 * d * r ** .5) + 1))


def fang(hi_b, y, src, kind, a=K.TAU, g=Q.__dict__.get("GAMMA", 0.01)):
    """anytimeCP-Run (arXiv 2611.20905, Algorithm 1) on the same source-target mixture, smallest allowed buffer."""
    L = np.log(5.19 / K.DELTA)
    c = {"stitched": 1 + 1.7 * np.sqrt(.72 * L) + 2.45 * L, "hoeffding": 1 + 1.7 * np.sqrt(.72 * L)}.get(kind) or 1 + margin("mixture", 1, 0)
    B = a / g - a + c; S = Sc = V = 0.0; N = 0; m = 0.0; n = len(y); hi = np.full(n, 100.0); order, ended = events.events(y); y = np.asarray(y); e = y - hi_b; got = np.zeros(n, bool); done = 0
    for t in range(n):
        for j in order[done:ended[t]]:                                                      # trips that have ended when trip t leaves
            if got[j]: z = float(y[j] > hi[j]); V += (z - (S / N if N else .5)) ** 2; N += 1; S += z; m = margin(kind, N, V)
            Sc = S + m
        done = ended[t]; eta = a + g * (a * done - Sc - B)
        if eta > 0:
            hi[t] = np.clip(hi_b[t] + Q.quantile(src, Q.M0, e[order[max(0, done - Q.W):done]], 1 - min(eta, 1), False), -10, 100); got[t] = True
    return hi


def job(a):
    lv, p = a; g = K.load(lv); r = g["RAW"][p]; y = r["y"]; H = Q.spare_table(len(y)); rows = []; keep = {}
    ys = r["y_stress"]; t0 = int(r["stress_start"]); own = (r["veh"] == str(r["stress_vehicle"])) & (np.arange(len(y)) >= t0)
    for sd in g["SEEDS"]:
        o, z, sh = r[f"o_{sd}"], r[f"o_stress_{sd}"], r["src_hi"]; C = lambda o, y, sl, sh: g["calib"](o[:, 0], o[:, 2], y, sl, sh)
        X = {"A3 raw": np.clip(o[:, 2], -10, 100), "TCQR": C(o, y, r["src_lo"], sh)[1], "Earned": Q.earned(o[:, 2], y, sh, H, **SET)[0],
             "Fixed 0.02": Q.earned(o[:, 2], y, sh, fixed=.02)[0], "Fixed 0.05": Q.earned(o[:, 2], y, sh, fixed=.05)[0]}
        for k in ("stitched", "hoeffding", "mixture"): X[f"anytimeCP {k}"] = fang(o[:, 2], y, sh, k)
        S = {"TCQR": C(z, ys, r["src_lo"], sh)[1], "Earned": Q.earned(z[:, 2], ys, sh, H, **SET)[0]}
        if lv == "L1":
            f = r[f"of_{sd}"]; X["FL TCQR"] = C(f, y, r[f"fl_src_lo_{sd}"], r[f"fl_src_hi_{sd}"])[1]; X["FL Earned"] = Q.earned(f[:, 2], y, r[f"fl_src_hi_{sd}"], H, **SET)[0]
            keep |= {f"tcqr_{sd}": X["TCQR"], f"earned_{sd}": X["Earned"]}
        for m, h in X.items():
            inf = h < K.CAP; row = dict(level=lv, platform=p, seed=sd, method=m, n=len(y), **Q.stats(y, h))
            row |= dict(first_info=np.flatnonzero(inf)[0] + 1 if inf.any() else np.inf, full_share=1 - inf.mean(), over_info=np.maximum(h - y, 0)[inf].mean() if inf.any() else np.nan)
            if m in S: row["miss_changed"] = (ys > S[m])[own].mean()
            rows.append(row)
    if keep: np.savez(f"results/earned_hi_L1_{p}.npz", y=y, **keep)
    return rows


if __name__ == "__main__":
    J = [(l, p) for p in ("PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3") for l in ("L0", "L1", "L2")]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(sum(ex.map(job, J), []))
    d.to_csv("results/earned_eval.csv", index=False)
    a = d.groupby(["level", "method", "platform"]).mean(numeric_only=True).groupby(["level", "method"]).mean()[["cert_share", "held", "end", "miss", "over", "over_info", "pin", "full", "full_share", "over20", "sev", "miss_changed"]]
    a["ncert"] = np.isfinite(d["first"]).groupby([d.level, d.method]).sum(); a["nalarm"] = d.groupby(["level", "method"]).alarm.sum()
    a["med_first"] = d["first"].clip(upper=1e4).groupby([d.level, d.method]).median(); print(a.round(3).to_string())
    w = d[d.method.isin(["TCQR", "Earned"])].pivot_table(index=["level", "platform"], columns="method", values=["cert_share", "over"]); print(w.round(2).to_string())
    print(d[(d.level == "L1") & d.method.str.startswith("any")].groupby(["method", "platform"])[["first_info", "full_share"]].mean().unstack(0).round(2).to_string())

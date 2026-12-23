"""Extensions IV, E12 (online shortfall risk control, TCQR-R) and E13 (per-driver risk levels),
from the saved raw A3 quantiles. Usage: python upgrades.py --inputs=L1"""
import sys
import numpy as np, pandas as pd

_src = open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0]
exec(_src)          # L, PL, RAW, EXT, SEEDS, wq, calib, score, variants, constants

B_CAP, ETA, BETAS = 20.0, 1.0, (0.05, 0.10, 0.20)
SOCS, R = np.array([15, 20, 25, 30, 35, 40.0]), 10.0
GRID = (0.02, 0.04, 0.06, 0.10, 0.14, 0.20, 0.30)
out = []


def dec(y, hi):
    short = np.maximum(y - hi, 0)
    return dict(shortfall=short.mean(), violation=(short > 0).mean(), severe=(short > 5).mean(),
                over=np.maximum(hi - y, 0).mean())


def tcqr_r(r, sd, y, beta):
    o = r[f"o_{sd}"]
    lo, _ = calib(o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])                # lower tail: TCQR
    _, hb = calib(o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"], aci=False)     # fixed-level mixture quantile
    th, hi, th_max = 0.0, np.zeros(len(y)), 0.0
    for t in range(len(y)):
        hi[t] = min(hb[t] + th, 100.0)
        loss = min(max(y[t] - hi[t], 0.0), B_CAP)
        th += ETA * (loss - beta)
        th_max = max(th_max, abs(th))
    return lo, hi, th_max


# ------------------------------------------------------------------ E12
rows, sweep = [], []
for p in PL:
    r = RAW[p]; y = r["y"]
    for sd in SEEDS:
        for b in BETAS:
            lo, hi, thm = tcqr_r(r, sd, y, b)
            s = score(y, lo, hi)
            rows.append(dict(method=f"TCQR-R (beta={b})", platform=p, seed=sd, T=len(y), theta_max=thm,
                             cover=s["cover"].mean(), winkler=s["wink"].mean(), **dec(y, hi)))
        for al in GRID:
            lo, hi = calib(r[f"o_{sd}"][:, 0], r[f"o_{sd}"][:, 2], y, r["src_lo"], r["src_hi"], al)
            s = score(y, lo, hi, 0.10)
            sweep.append(dict(alpha=al, platform=p, seed=sd, cover=s["cover"].mean(), **dec(y, hi)))
        hi = np.clip(r[f"o_{sd}"][:, 2], -10, 100)
        rows.append(dict(method="A3 raw band", platform=p, seed=sd, T=len(y), **dec(y, hi)))
D = pd.DataFrame(rows)
SW = pd.DataFrame(sweep)
mac = D.groupby(["method", "seed"]).mean(numeric_only=True).groupby("method").mean()
tq = SW[SW.alpha == 0.10].groupby("seed").mean(numeric_only=True).mean()
mac.loc["TCQR (alpha=0.10)", ["shortfall", "violation", "severe", "over", "cover"]] = tq[["shortfall", "violation", "severe", "over", "cover"]]
out.append(f"### E12 online shortfall risk control, inputs {L} (macro over platforms, 3 seeds)\n"
           + mac[["shortfall", "violation", "severe", "over", "cover", "winkler"]].round(4).to_markdown())

# per-platform realised shortfall vs beta (the guarantee is per stream)
pp = D[D.method.str.startswith("TCQR-R")].groupby(["method", "platform"]).shortfall.mean().unstack().round(3)
out.append("\nRealised mean shortfall per platform (pp; target = beta)\n" + pp.to_markdown())

# matched over-reservation: interpolate TCQR's alpha sweep at TCQR-R's over-reservation (macro)
swm = SW.groupby(["alpha", "seed"]).mean(numeric_only=True).groupby("alpha").mean().sort_values("over")
mt = []
for b in BETAS:
    m = mac.loc[f"TCQR-R (beta={b})"]
    ok = swm.over.min() <= m.over <= swm.over.max()
    f = (lambda c: float(np.interp(m.over, swm.over, swm[c]))) if ok else (lambda c: np.nan)
    mt.append({"beta": b, "over-reservation (pp)": m.over, "TCQR-R shortfall": m.shortfall, "TCQR shortfall at same over": f("shortfall"),
               "TCQR-R severe": m.severe, "TCQR severe at same over": f("severe"),
               "TCQR-R violation": m.violation, "TCQR violation at same over": f("violation")})
out.append("\nAt matched mean over-reservation (TCQR's alpha swept 0.02-0.30, interpolated; NaN = outside TCQR's range)\n"
           + pd.DataFrame(mt).round(4).to_markdown(index=False))

# theorem check (Feldman et al. 2023 style bound): |avg loss - beta| <= (theta_max + eta*B)/(eta*T)
chk = D[D.method.str.startswith("TCQR-R")].copy()
chk["beta"] = chk.method.str.extract(r"beta=([\d.]+)").astype(float)
chk["gap"] = (chk.shortfall - chk.beta).abs()
chk["bound"] = (chk.theta_max + ETA * B_CAP) / (ETA * chk["T"])
chk["ok"] = chk.gap <= chk.bound
out.append(f"\nRisk-control bound holds in {int(chk.ok.sum())}/{len(chk)} platform x seed x beta runs; "
           f"bound < 0.5 pp (informative) in {int((chk.bound < 0.5).sum())}.")

# ------------------------------------------------------------------ E13 per-driver levels
PROF = {0: ("cautious", 0.04), 1: ("standard", 0.10), 2: ("relaxed", 0.20)}


def per_driver(r, sd, y, amap):
    o = r[f"o_{sd}"]; veh = r["veh"]
    lo_b, hi_b = o[:, 0], o[:, 2]
    es_lo, es_hi = r["src_lo"], r["src_hi"]
    et_lo, et_hi = lo_b - y, y - hi_b
    ws = np.full(len(es_lo), M0 / len(es_lo))
    a = {}
    lo, hi = np.zeros(len(y)), np.zeros(len(y))
    for i in range(len(y)):
        v = veh[i]; al = amap[v]
        a.setdefault(v, [al / 2, al / 2])
        idx = np.arange(max(0, i - W), i)
        c = [np.clip(wq(np.r_[es, et[idx]], np.r_[ws, np.ones(len(idx))], 1 - a[v][k]), -1e3, 1e3)
             for k, (es, et) in enumerate(((es_lo, et_lo), (es_hi, et_hi)))]
        lo[i], hi[i] = lo_b[i] - c[0], hi_b[i] + c[1]
        a[v][0] += GAMMA * (al / 2 - float(y[i] < lo[i]))
        a[v][1] += GAMMA * (al / 2 - float(y[i] > hi[i]))
    return np.clip(lo, -10, 100), np.clip(hi, -10, 100)


allv = sorted({v for p in PL for v in RAW[p]["veh"]})
prof = {v: PROF[i % 3] for i, v in enumerate(allv)}
amap = {v: prof[v][1] for v in allv}
vr = []
for p in PL:
    r = RAW[p]; y = r["y"]; veh = r["veh"]
    for sd in SEEDS:
        lo, hi = per_driver(r, sd, y, amap)
        for v in np.unique(veh):
            m = veh == v
            short = SOCS[None, :] - y[m, None] < R
            charge = SOCS[None, :] - hi[m, None] < R
            al = amap[v]; Tv = int(m.sum())
            vr.append(dict(platform=p, vehicle=v, seed=sd, profile=prof[v][0], alpha=al, T=Tv,
                           upper_miss=float((y[m] > hi[m]).mean()), lower_miss=float((y[m] < lo[m]).mean()),
                           violation=float((~charge & short).mean()), unnecessary=float((charge & ~short).mean()),
                           bound=(1 - al / 2 + GAMMA) / (GAMMA * Tv)))
V = pd.DataFrame(vr)
V["ok"] = (V.upper_miss - V.alpha / 2).abs() <= V.bound
# trip-weighted per profile (pooled over vehicles), averaged over seeds
g = V.assign(w_up=V.upper_miss * V["T"], w_v=V.violation * V["T"], w_u=V.unnecessary * V["T"]) \
     .groupby(["profile", "seed"])[["w_up", "w_v", "w_u", "T"]].sum()
g = g.assign(upper_miss=g.w_up / g["T"], violation=g.w_v / g["T"], unnecessary=g.w_u / g["T"]).groupby("profile").mean()
g["target upper miss"] = [dict(cautious=0.02, standard=0.05, relaxed=0.10)[k] for k in g.index]
g["vehicles"] = V.groupby("profile").vehicle.nunique()
g["trips"] = V[V.seed == 0].groupby("profile")["T"].sum()
out.append(f"\n### E13 per-driver risk levels, inputs {L} (pooled over vehicles in each profile, 3 seeds)\n"
           + g[["vehicles", "trips", "target upper miss", "upper_miss", "violation", "unnecessary"]].round(4).to_markdown())
vv = V.groupby(["vehicle", "profile", "alpha"]).agg(T=("T", "first"), upper_miss=("upper_miss", "mean")).reset_index()
vv["abs_err"] = (vv.upper_miss - vv.alpha / 2).abs()
big = vv[vv["T"] >= 100]
out.append(f"\nPer-vehicle Theorem 1 check: holds for {int(V.ok.sum())}/{len(V)} vehicle x seed streams. "
           f"Vehicles with >= 100 trips: {len(big)}, mean |upper miss - alpha/2| = {big.abs_err.mean():.3f} "
           f"(max {big.abs_err.max():.3f}).")
out.append("\n" + big.sort_values(["profile", "T"]).round(3).to_markdown(index=False))

txt = "\n".join(out)
open(f"results/upgrades_{L}.md", "w", encoding="utf-8").write(txt)
print(txt)

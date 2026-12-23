"""Empirical check of Theorem 1 / Proposition 3 (THEORY.md) and reserve-aware decision metrics (E5).
Usage: python theory_check.py --inputs=L1"""
import json, sys
import numpy as np, pandas as pd

L = next(a.split("=")[1] for a in sys.argv if a.startswith("--inputs="))
ALPHA, GAMMA, R = 0.10, 0.01, 10.0
C = json.load(open(f"results/lopo_curves_{L}.json"))
PL = sorted(C)
EX = {p: json.load(open(f"results/ext_partial_{L}/{p}.json")) for p in PL}
bound = lambda T: (max(ALPHA / 2, 1 - ALPHA / 2) + GAMMA) / (GAMMA * T)
band = lambda o: np.digitize(np.asarray(o, float), [5.0000001, 20.0000001])
out = []

# ---- Theorem 1: per-tail realised miss vs bound (seed-0 curves, which carry lo/hi)
rows = []
for m in ("B3+TCQR", "FL-B3+TCQR", "B3+TCQR-G"):
    for p in PL:
        c, y = EX[p]["curves"][m], np.array(EX[p]["meta"]["dsoc"])
        lo, hi = np.array(c["lo"]), np.array(c["hi"])
        up, dn = (y > hi).mean(), (y < lo).mean()
        T = len(y)
        r = dict(method=m, platform=p, T=T, upper_miss=up, lower_miss=dn, bound=bound(T),
                 upper_ok=abs(up - ALPHA / 2) <= bound(T) + 1e-12, lower_ok=abs(dn - ALPHA / 2) <= bound(T) + 1e-12)
        if m.endswith("-G"):
            g = band(EX[p]["meta"]["oat_c"])
            worst = 0.0
            for b in range(3):
                s = g == b
                if s.sum():
                    worst = max(worst, abs((y[s] > hi[s]).mean() - ALPHA / 2) - bound(s.sum()))
            r["max_group_excess_over_bound"] = worst
        rows.append(r)
    out.append("")
D = pd.DataFrame(rows)
out.append(f"### Theorem 1 check, inputs {L} (seed 0). Bound = (0.95 + 0.01)/(0.01 T)\n" + D.round(3).to_markdown(index=False))
out.append("\nlow_level_events per platform: " + str({p: EX[p]["extra"].get("low_level_events") for p in PL}))


# ---- E5 reserve-aware decision metrics
def shortfall(p, m):
    if m in EX[p]["curves"]:
        c = EX[p]["curves"][m]; y = np.array(EX[p]["meta"]["dsoc"])
        hi = np.array(c["hi"]); s = np.maximum(y - hi, 0); over = np.maximum(hi - y, 0).mean()
        return s, over, hi
    c = C[p]["curves"][m]
    w, wd, u = np.array(c["wink"]), np.array(c["width"]), np.array(c["upper"])
    return np.where(u == 1, (w - wd) / (2 / ALPHA), 0.0), np.nan, None


rows = {}
for m in ["SCP", "CQR", "ACI", "RECAL", "B1_stacking_A1feats", "PROP", "B3_online_QRNN", "B3+PROPcal_noCorr",
          "B3+TCQR", "B3+TCQR-G", "FL-B3", "FL-B3+TCQR", "FL-B3+TCQR-G"]:
    v, sev, dep, ov, safe_viol, safe_n = [], [], [], [], 0, 0
    for p in PL:
        s, over, hi = shortfall(p, m)
        v.append((s > 0).mean()); sev.append((s > 5).mean()); dep.append(s.mean()); ov.append(over)
        if hi is not None:                                         # second view with recorded start SOC
            soc0 = np.array(EX[p]["meta"]["soc_start"]); y = np.array(EX[p]["meta"]["dsoc"])
            safe = soc0 - hi >= R
            safe_n += safe.sum(); safe_viol += (safe & (soc0 - y < R)).sum()
    rows[m] = {"violation (arr<R)": np.mean(v), "severe (arr<R-5pp)": np.mean(sev),
               "mean shortfall pp": np.mean(dep), "mean over-reservation pp": np.nanmean(ov) if not all(np.isnan(ov)) else np.nan,
               "declared-safe trips (start SOC view)": safe_n if m in EX[PL[0]]["curves"] else np.nan,
               "of which ended < 10%": safe_viol if m in EX[PL[0]]["curves"] else np.nan}
out.append(f"\n### E5 reserve-aware decision metrics, inputs {L} (macro over platforms; seed-0 curves)\n"
           + pd.DataFrame(rows).T.round(4).to_markdown())
txt = "\n".join(out)
open(f"results/theory_decision_{L}.md", "w", encoding="utf-8").write(txt)
print(txt)

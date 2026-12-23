"""Combine main-run baselines and extensions; conditional coverage (temperature x distance terciles) and
paired block bootstrap. Usage: python ext_analyze.py --inputs=L1"""
import json, sys
import numpy as np, pandas as pd

L = next(a.split("=")[1] for a in sys.argv if a.startswith("--inputs="))
C = json.load(open(f"results/lopo_curves_{L}.json"))
R = json.load(open(f"results/lopo_metrics_{L}.json"))
PL = sorted(C)
EX = {p: json.load(open(f"results/ext_partial_{L}/{p}.json")) for p in PL}
BASE = ["SCP", "CQR", "ACI", "RECAL", "B1_stacking_A1feats", "PROP"]
NEW = ["B3_online_QRNN", "B3+PROPcal_noCorr", "B3+CQRmix", "B3+TCQR", "B3+TCQR-G", "FL-B3", "FL-B3+TCQR", "FL-B3+TCQR-G"]
ALL = BASE + NEW


def get(p, m):
    return (EX[p]["curves"][m], EX[p]["res"][m]) if m in NEW else (C[p]["curves"][m], R[p][m])


out = []
rows = {}
for m in ALL:
    r = {k: np.mean([get(p, m)[1][k] for p in PL]) for k in ("mae", "picp", "mpiw", "winkler", "upper_miss")}
    r["worst_platform_cov"] = min(get(p, m)[1]["picp"] for p in PL)
    r["cov_first20"] = np.mean([np.mean(get(p, m)[0]["cover"][:20]) for p in PL])
    wc, gap = [], []
    for p in PL:
        meta = EX[p]["meta"]
        cov = np.array(get(p, m)[0]["cover"])
        t = pd.qcut(pd.Series(meta["oat_c"]).rank(method="first"), 3, labels=False)
        d = pd.qcut(pd.Series(meta["dist_km"]).rank(method="first"), 3, labels=False)
        cells = [cov[(t == i) & (d == j)] for i in range(3) for j in range(3)]
        cells = [c.mean() for c in cells if len(c) >= 10]
        wc.append(min(cells)); gap.append(np.mean(np.abs(np.array(cells) - 0.9)))
    r["worst_cell_cov"], r["cell_gap"] = np.mean(wc), np.mean(gap)
    rows[m] = r
T = pd.DataFrame(rows).T
out.append(f"### Macro summary, inputs {L}\n" + T.round(3).to_markdown())

rng = np.random.default_rng(0)
B = 2000
for ref in ("B3+TCQR", "B3+TCQR-G", "FL-B3+TCQR"):
    res = {}
    for m in [x for x in ALL if x != ref]:
        dw, dg, du = np.zeros(B), np.zeros(B), np.zeros(B)
        for p in PL:
            blk = np.array(EX[p]["meta"]["block"]); ub = np.unique(blk)
            idx = {b: np.where(blk == b)[0] for b in ub}
            a, b_ = get(p, ref)[0], get(p, m)[0]
            w = np.array(a["wink"]) - np.array(b_["wink"])
            ca, cb = np.array(a["cover"]), np.array(b_["cover"])
            ua, ubm = np.array(a["upper"]), np.array(b_["upper"])
            for k in range(B):
                ii = np.concatenate([idx[x] for x in rng.choice(ub, len(ub))])
                dw[k] += w[ii].mean() / len(PL)
                dg[k] += (abs(ca[ii].mean() - .9) - abs(cb[ii].mean() - .9)) / len(PL)
                du[k] += (ua[ii].mean() - ubm[ii].mean()) / len(PL)
        res[m] = {"dWinkler lo": np.quantile(dw, .025), "dWinkler hi": np.quantile(dw, .975),
                  "d|cov-.9| lo": np.quantile(dg, .025), "d|cov-.9| hi": np.quantile(dg, .975),
                  "dUpperMiss lo": np.quantile(du, .025), "dUpperMiss hi": np.quantile(du, .975)}
    out.append(f"\n### Paired block bootstrap 95% CIs, {ref} minus method (negative = {ref} better)\n"
               + pd.DataFrame(res).T.round(3).to_markdown())
txt = "\n".join(out)
open(f"results/ext_analysis_{L}.md", "w", encoding="utf-8").write(txt)
print(txt)

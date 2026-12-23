"""Tables, early-trip coverage and paired block-bootstrap tests from results/lopo_*.json."""
import json, sys
import numpy as np, pandas as pd

tag = ("_quick" if "--quick" in sys.argv else "") + next((f"_{a.split('=')[1]}" for a in sys.argv
                                                          if a.startswith("--inputs=")), "")
R = json.load(open(f"results/lopo_metrics{tag}.json"))
C = json.load(open(f"results/lopo_curves{tag}.json"))
SHOW = ["SCP", "CQR", "WCP", "ACI", "RECAL", "B1_stacking_A1feats", "B1plus_stacking_ourfeats", "B3_online_QRNN",
        "PROP_noCorr", "PROP_noACI", "PROP", "B3+PROPcal_noCorr", "B3+PROPcal"]
out = []

M = pd.concat({k: pd.DataFrame(v).T for k, v in R.items()}).loc[(slice(None), SHOW), :]
for col in ["mae", "picp", "mpiw", "winkler", "upper_miss"]:
    t = M[col].unstack(0)
    t["macro"] = t.mean(1)
    if col == "picp":
        t["worst"] = t.drop(columns="macro").min(1)
        t["mean|cov-0.9|"] = (t.drop(columns=["macro", "worst"]) - 0.9).abs().mean(1)
    out.append(f"\n### {col}\n" + t.loc[SHOW].round(3).to_markdown())

# coverage by position in the target stream (cold start)
rows = {}
for m in SHOW:
    r = {}
    for lo_, hi_ in ((0, 20), (20, 100), (100, 10 ** 6)):
        v = [np.mean(C[p]["curves"][m]["cover"][lo_:hi_]) for p in C if len(C[p]["curves"][m]["cover"]) > lo_]
        r[f"trips {lo_ + 1}-{hi_ if hi_ < 10 ** 6 else 'end'}"] = np.mean(v)
    rows[m] = r
out.append("\n### Coverage by trip index (macro over platforms)\n" + pd.DataFrame(rows).T.round(3).to_markdown())

# paired block bootstrap: Winkler(ref) - Winkler(m), blocks = vehicle-week, resampled within platform
B = 2000
for REF in ("PROP", "B3+PROPcal"):
    rng = np.random.default_rng(0)
    res = {}
    for m in [x for x in SHOW if x != REF]:
        diffs, cov_gap, umiss = np.zeros(B), np.zeros(B), np.zeros(B)
        for p in C:
            blk = np.array(C[p]["meta"]["block"])
            ub = np.unique(blk)
            idx = {b: np.where(blk == b)[0] for b in ub}
            d = np.array(C[p]["curves"][REF]["wink"]) - np.array(C[p]["curves"][m]["wink"])
            cp, cm = np.array(C[p]["curves"][REF]["cover"]), np.array(C[p]["curves"][m]["cover"])
            for b in range(B):
                ii = np.concatenate([idx[x] for x in rng.choice(ub, len(ub))])
                diffs[b] += d[ii].mean() / len(C)
                cov_gap[b] += (abs(cp[ii].mean() - 0.9) - abs(cm[ii].mean() - 0.9)) / len(C)
        point = np.mean([np.mean(np.array(C[p]["curves"][REF]["wink"]) - np.array(C[p]["curves"][m]["wink"]))
                         for p in C])
        res[m] = {"dWinkler": point, "95% CI lo": np.quantile(diffs, .025), "95% CI hi": np.quantile(diffs, .975),
                  "P(ref worse)": np.mean(diffs >= 0),
                  "d|cov-0.9| CI lo": np.quantile(cov_gap, .025), "d|cov-0.9| CI hi": np.quantile(cov_gap, .975)}
    out.append(f"\n### Paired block bootstrap vs {REF}, macro over platforms (negative = {REF} better; "
               "seed-0 curves)\n" + pd.DataFrame(res).T.round(3).to_markdown())
txt = "\n".join(out)
open(f"results/analysis{tag}.md", "w", encoding="utf-8").write(txt)
print(txt)

"""E23 (PROTOCOL.md Extensions V): in-domain sanity check of the A1 stacking re-implementation.
Per platform, 5-fold GroupKFold by vehicle-week; A1 with its own 3 features and with ours; LightGBM on ours."""
import sys
sys.argv = [sys.argv[0], "--inputs=L1"]
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from lightgbm import LGBMRegressor
import experiment as E

rows = {}
for p, D in E.T.groupby("platform"):
    D = D.reset_index(drop=True)
    D[E.FE] = D[E.FE].fillna(D[E.FE].median()).fillna(0)          # i3 has no map attributes
    y = D.dsoc.to_numpy()
    pa, pb, pl = np.zeros(len(D)), np.zeros(len(D)), np.zeros(len(D))
    for tr, va in GroupKFold(5).split(D, groups=D.block):
        pa[va] = E.fit_a1(D.iloc[tr], E.FA1)(D.iloc[va])[0]
        pb[va] = E.fit_a1(D.iloc[tr], E.FE)(D.iloc[va])[0]
        m = LGBMRegressor(**E.LGB).fit(D.iloc[tr][E.FE], y[tr])
        pl[va] = m.predict(D.iloc[va][E.FE])
    rows[p] = {"trips": len(D), "A1 (its 3 features)": np.abs(y - pa).mean(), "A1 (our features)": np.abs(y - pb).mean(),
               "LightGBM (our features)": np.abs(y - pl).mean(), "median dSOC": np.median(y)}
R = pd.DataFrame(rows).T
R.loc["macro"] = R.mean()
open("results/e23_a1_indomain_L1.md", "w").write("# E23 in-domain MAE (pp), 5-fold by vehicle-week, inputs L1\n\n" + R.round(3).to_markdown())
print(R.round(3).to_markdown())

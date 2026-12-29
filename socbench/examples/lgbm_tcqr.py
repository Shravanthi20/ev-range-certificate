"""Example: LightGBM quantile forecaster + TCQR calibration on SOC-Bench.
Run:  python examples/lgbm_tcqr.py path/to/trips.parquet L1"""
import sys
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import GroupKFold
import socbench as sb

FEATS = [f for f in sb.FEATURES]


class LGBMQuantileTCQR:
    def fit(self, S):
        X, y = S[FEATS], S.dsoc
        prm = dict(n_estimators=300, learning_rate=0.05, num_leaves=15, verbose=-1, n_jobs=2)
        self.m = {a: lgb.LGBMRegressor(objective="quantile", alpha=a, **prm).fit(X, y) for a in (0.05, 0.5, 0.95)}
        lo_s, hi_s = np.zeros(len(S)), np.zeros(len(S))                 # out-of-fold source exceedances
        for tr, va in GroupKFold(5).split(X, y, S.block):
            ml = lgb.LGBMRegressor(objective="quantile", alpha=0.05, **prm).fit(X.iloc[tr], y.iloc[tr])
            mh = lgb.LGBMRegressor(objective="quantile", alpha=0.95, **prm).fit(X.iloc[tr], y.iloc[tr])
            lo_s[va] = ml.predict(X.iloc[va]) - y.iloc[va]
            hi_s[va] = y.iloc[va] - mh.predict(X.iloc[va])
        self.cal = sb.TCQR()
        self.cal.set_source(lo_s, hi_s)

    def predict(self, x):
        X = x[FEATS].to_frame().T.astype(float)
        ql, qm, qh = (float(self.m[a].predict(X)[0]) for a in (0.05, 0.5, 0.95))
        lo, hi = self.cal.interval(ql, qh, x.name)
        return lo, qm, hi

    def update(self, x, y, energy_kwh):
        self.cal.update(y, x.name)


if __name__ == "__main__":
    T = sb.load_trips(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "L1")
    res = sb.evaluate(LGBMQuantileTCQR, T, FEATS)
    print(sb.score(res).round(3).to_string())

"""Extensions IV, E14: TCQR around other forecaster families (LightGBM quantile, NGBoost Normal).
Usage: python forecasters.py --inputs=L1"""
import os, sys, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("OMP_NUM_THREADS", "2")
import numpy as np, pandas as pd
import lightgbm as lgb
from scipy.stats import norm
from folds import GroupKFold
from ngboost import NGBRegressor
from ngboost.distns import Normal
import experiment as E, events

_src = open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0]
_src = _src.replace('RAW = {p: dict(np.load(f"{PART}/{p}_raw.npz", allow_pickle=True)) for p in PL}', "RAW = {}") \
           .replace('EXT = {p: json.load(open(f"{PART}/{p}.json")) for p in PL}', "EXT = {}")
exec(_src)          # wq, calib, score, constants
QS = (ALPHA / 2, 0.5, 1 - ALPHA / 2)


def prep(Tt, c0):
    Tt = Tt.copy()
    Tt["cap_kwh"] = E.online_capacity(Tt, c0)
    Tt["dsoc_phys"] = 100 * Tt.e_phys / Tt.cap_kwh
    return Tt


class LGBQ:
    name = "LightGBM-QR"

    def fit(self, D):
        self.m = [lgb.LGBMRegressor(objective="quantile", alpha=q, **E.LGB).fit(D[E.FE], D.y_e) for q in QS]
        return self

    def q(self, D):
        return np.sort(np.column_stack([m.predict(D[E.FE]) for m in self.m]), 1)


class NGB:
    name = "NGBoost-Normal"

    def fit(self, D):
        self.med = D[E.FE].median()
        self.m = NGBRegressor(Dist=Normal, n_estimators=500, learning_rate=0.03, verbose=False, random_state=0) \
            .fit(D[E.FE].fillna(self.med).to_numpy(), D.y_e.to_numpy())
        return self

    def q(self, D):
        d = self.m.pred_dist(D[E.FE].fillna(self.med).to_numpy())
        return np.column_stack([norm.ppf(q, d.params["loc"], d.params["scale"]) for q in QS])


def run(F, target):
    S = E.T[E.T.platform != target]
    Tt = E.T[E.T.platform == target].sort_values("start_time").reset_index(drop=True)
    Tt = prep(Tt, float(np.median(E.cap.drop(target))))
    y = events.Stream(Tt.dsoc.to_numpy(), *events.of(Tt))                    # outcomes carry the order of the arrivals (Extensions XXIV)
    qs = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        qs[va] = F().fit(S.iloc[tr]).q(S.iloc[va]) * 100 / S.cap_kwh.to_numpy()[va, None]
    ys = S.dsoc.to_numpy()
    s_lo, s_hi = qs[:, 0] - ys, ys - qs[:, 2]
    o = F().fit(S).q(Tt) * 100 / Tt.cap_kwh.to_numpy()[:, None]
    lb, ub = o[:, 0], o[:, 2]
    meth = {"raw band": (np.clip(lb, -10, 100), np.clip(ub, -10, 100)),
            "source-only CQR": calib(lb, ub, y, s_lo, s_hi, use_target=False, aci=False),
            "target-only recal": calib(lb, ub, y, s_lo, s_hi, m0=0, aci=False),
            "TCQR": calib(lb, ub, y, s_lo, s_hi)}
    np.savez(f"results/families_{E.INPUTS}_{F.name}_{target}.npz", y=y, lo=meth["TCQR"][0], hi=meth["TCQR"][1],   # E26
             raw_lo=meth["raw band"][0], raw_hi=meth["raw band"][1], order=events.events(y)[0], ended=events.events(y)[1])
    rows = []
    for m, (lo, hi) in meth.items():
        s = score(y, lo, hi)
        short = np.maximum(y - hi, 0)
        rows.append(dict(forecaster=F.name, method=m, platform=target, mae=np.abs(y - o[:, 1]).mean(),
                         picp=s["cover"].mean(), first20=s["cover"][:20].mean(), mpiw=s["width"].mean(),
                         winkler=s["wink"].mean(), upper_miss=s["upper"].mean(), severe=(short > 5).mean(),
                         full_first20=int((hi[:20] >= 99.999).sum()), full_all=int((hi >= 99.999).sum())))   # revision E19
    return rows


FAM = next((a.split("=")[1] for a in sys.argv if a.startswith("--family=")), "")      # E26: run one family, npz only


def job(a):
    r = run({F.name: F for F in (LGBQ, NGB)}[a[0]], a[1]); print(*a, "done", flush=True); return r


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex: rows = sum(ex.map(job, [(F.name, p) for F in (NGB, LGBQ) if FAM in ("", F.name) for p in E.PLATFORMS[::-1]]), [])
    if FAM: sys.exit()
    D = pd.DataFrame(rows)
    D.to_csv(f"results/forecasters_{E.INPUTS}_rev.csv", index=False)       # revision: + full-range counts
    mac = D.groupby(["forecaster", "method"]).mean(numeric_only=True)
    mac["worst_platform"] = D.groupby(["forecaster", "method"]).picp.min()
    txt = (f"### E14 TCQR on other forecaster families, inputs {E.INPUTS} (macro over 6 unseen platforms)\n"
           + mac[["mae", "picp", "worst_platform", "first20", "mpiw", "winkler", "upper_miss", "severe", "full_first20", "full_all"]].round(3).to_markdown())
    open(f"results/forecasters_{E.INPUTS}_rev.md", "w", encoding="utf-8").write(txt)
    print(txt)

"""E23 (PROTOCOL.md Extensions V): in-domain sanity check of the A1 stacking re-implementation.
Per platform, 5-fold GroupKFold by vehicle-week; A1 with its own 3 features and with ours; LightGBM on ours.
The fits are independent and seeded; they run in parallel. Options: --types=A,B  --out=FILE  --workers=N"""
import os
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(v, "1")
import sys
OPT = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
sys.argv = [sys.argv[0], "--inputs=L1"]


def job(p, fold, kind):
    sys.argv = ["x", "--inputs=L1"]; sys.path.insert(0, os.getcwd())
    import warnings; warnings.filterwarnings("ignore")
    import numpy as np
    from sklearn.model_selection import GroupKFold
    from lightgbm import LGBMRegressor
    import experiment as E
    E.NJ = 1; make = E.a1_learners
    def one_core():
        L = make()
        for m in L.values():
            if "n_jobs" in m.get_params(deep=False): m.set_params(n_jobs=1)
        return L
    E.a1_learners = one_core
    D = E.T[E.T.platform == p].reset_index(drop=True)
    D[E.FE] = D[E.FE].fillna(D[E.FE].median()).fillna(0)          # i3 has no map attributes
    y = D.dsoc.to_numpy(); tr, va = list(GroupKFold(5).split(D, groups=D.block))[fold]
    if kind == "lgb": q = LGBMRegressor(**E.LGB).fit(D.iloc[tr][E.FE], y[tr]).predict(D.iloc[va][E.FE])
    else: q = E.fit_a1(D.iloc[tr], E.FA1 if kind == "a1" else E.FE)(D.iloc[va])[0]
    return p, kind, float(np.abs(y[va] - q).sum()), len(D), float(np.median(y))


if __name__ == "__main__":
    import time, pandas as pd
    from concurrent.futures import ProcessPoolExecutor, as_completed
    import experiment as E
    n = E.T.platform.value_counts(); types = OPT["types"].split(",") if "types" in OPT else list(n.index); t0 = time.time()
    J = sorted([(p, f, k) for p in types for f in range(5) for k in ("a1", "ours", "lgb")], key=lambda j: -n[j[0]]); res = []
    with ProcessPoolExecutor(int(OPT.get("workers", 5))) as X:
        for f in as_completed([X.submit(job, *j) for j in J]): res.append(f.result()); print(len(res), "of", len(J), res[-1][:2], round(time.time() - t0), "s", flush=True)
    r = pd.DataFrame(res, columns=["p", "k", "s", "n", "med"]); s = r.groupby(["p", "k"]).s.sum().unstack(); m = r.groupby("p")[["n", "med"]].first()
    R = pd.DataFrame({"trips": m.n, "A1 (its 3 features)": s.a1 / m.n, "A1 (our features)": s.ours / m.n, "LightGBM (our features)": s.lgb / m.n, "median dSOC": m.med}).rename_axis(None)
    R.loc["macro"] = R.mean()
    open(OPT.get("out", "results/e23_a1_indomain_L1.md"), "w").write("# E23 in-domain MAE (pp), 5-fold by vehicle-week, inputs L1\n\n" + R.round(3).to_markdown())
    print(R.round(3).to_markdown())

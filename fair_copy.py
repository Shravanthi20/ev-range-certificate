"""E37 (PROTOCOL.md, Extensions XV): the rebuilt baseline within one vehicle type. First 70 % of the trips for training, last 30 % for the test.
python fair_copy.py --inputs=L1 [--types=A,B]   -> results/fair_copy.csv"""
import sys, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(1)
import final_test as F, tesla_test as TS
E = F.E; DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV"]; TEST = ["VW_ID3", "CUPRA_Born", "Tesla_Model_3"]


def frame(p):
    if p in DEV: D = E.T[E.T.platform == p]
    elif p == "Tesla_Model_3": D = TS.tesla()
    elif p == "Audi_e-tron": import etron_test as ET; D = ET.etron()
    elif p in ("Smart_ED", "iMiEV_iOn"): import rwth_test as RT; D = RT.fleet(); D = D[D.platform == p]
    else: D = F.new_trips(); D = D[D.platform == p]
    D = D.sort_values("start_time").reset_index(drop=True); D["block"] = D.vehicle_id.astype(str) + "_" + pd.to_datetime(D.start_time).dt.strftime("%G%V"); return D


def job(a):
    p, s, lev = a; torch.set_num_threads(1); D = frame(p); n = int(.7 * len(D)); S, X = D.iloc[:n].reset_index(drop=True), D.iloc[n:].reset_index(drop=True); y = X.dsoc.to_numpy(); E.TAUS = torch.tensor([(1 - lev) / 2, .5, (1 + lev) / 2])
    if s == "lgb":
        import lightgbm as lgb; m = lgb.LGBMRegressor(**(E.LGB | dict(n_jobs=1))).fit(S[E.FE], S.y_e); q = m.predict(X[E.FE]) * 100 / X.cap_kwh; return dict(type=p, seed=s, level=lev, n_train=n, n_test=len(X), mae=float(np.abs(q - y).mean()))
    net = E._b3_train(S, s, *TS.CFG[0])[:3]; o = E._b3_online(*net, X, *TS.CFG[1]); off = E._b3_online(*net, X, 0., 0)
    c = lambda o: float(((y >= o[:, 0]) & (y <= o[:, 2])).mean()); return dict(type=p, seed=s, level=lev, n_train=n, n_test=len(X), mae=float(np.abs(o[:, 1] - y).mean()), cover=c(o), cover_frozen=c(off), width=float((o[:, 2] - o[:, 0]).mean()))


if __name__ == "__main__":
    t0 = time.time(); T = next((a[8:].split(",") for a in sys.argv if a.startswith("--types=")), DEV + TEST)
    J = [(p, s, l) for p in T for l in (.95, .90) for s in range(3)] + [(p, "lgb", .95) for p in T]
    with ProcessPoolExecutor(5) as X: R = pd.DataFrame(X.map(job, J))
    f = "results/fair_copy.csv"; old = pd.read_csv(f) if os.path.exists(f) else R[:0]; R = pd.concat([old[~old.type.isin(T)], R]); R.to_csv(f, index=False)
    print(R[R.seed != "lgb"].groupby(["level", "type"], sort=False)[["n_train", "n_test", "cover", "cover_frozen", "mae", "width"]].mean().round(3).to_string()); print(R[R.seed != "lgb"].groupby(["level", "type"]).cover.mean().groupby("level").agg(["mean", "min", "max"]).round(3).to_string()); print("LightGBM MAE", R[R.seed == "lgb"].set_index("type").mae.round(2).to_dict(), round(time.time() - t0), "s")

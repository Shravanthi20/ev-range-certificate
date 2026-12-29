"""Extensions XI, S1/S2: forecasts from the corrected development data. python clean_run.py --inputs=L1 dev|test raw|clean   (raw must reproduce the saved forecasts)"""
import sys, os, json, ast, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
MODE, KIND = sys.argv[2], sys.argv[3]
if KIND == "raw": os.environ["SOC_UNCORRECTED"] = "1"      # experiment.py corrects the data by default
import experiment as E
from folds import GroupKFold



if MODE == "test":

    import final_test as F, zoe_test as Z, tesla_test as TS


def oof(S, cfg):
    q = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        net, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); D = S.iloc[va]
        with torch.no_grad(): z = net(torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32)).numpy()
        q[va] = np.sort(z, 1) * 100 / D.cap_kwh.to_numpy()[:, None]
    y = S.dsoc.to_numpy(); return dict(src_lo=q[:, 0] - y, src_hi=y - q[:, 2], smed=q[:, 1])


def dev(p):
    torch.set_num_threads(2); T = E.T; S = T[T.platform != p]; X = T[T.platform == p].sort_values("start_time").reset_index(drop=True)
    X["cap_kwh"] = E.online_capacity(X, float(np.median(E.cap.drop(p)))); X["y_e"] = X.dsoc * X.cap_kwh / 100; cfg = ast.literal_eval(json.load(open(f"results/ext_partial_L1/{p}.json"))["cfg"]); r = oof(S, cfg)
    for s in range(3): r[f"o_{s}"] = E._b3_online(*E._b3_train(S, s, *cfg[0])[:3], X, *cfg[1])
    return p, r | dict(y=X.dsoc.to_numpy(), km=X.dist_km.to_numpy(), plan=X.dist_km.to_numpy(), veh=X.vehicle_id.to_numpy().astype(str), t=X.start_time.astype(str).to_numpy().astype(str), start=X.start_time.to_numpy(), end=X.end_time.to_numpy())


def test(s):
    torch.set_num_threads(2); cfg = Z.CFG
    if s == "oof": return oof(E.T, cfg)
    n = F.new_trips(); net = E._b3_train(E.T, s, *cfg[0])[:3]; X = {p: n[n.platform == p].sort_values("start_time").reset_index(drop=True) for p in ("VW_ID3", "CUPRA_Born")} | {"Renault_Zoe": Z.zoe().reset_index(drop=True), "Tesla_Model_3": TS.tesla().reset_index(drop=True)}
    return {p: (E._b3_online(*net, x, *cfg[1]), x) for p, x in X.items()}


if __name__ == "__main__":
    t0 = time.time(); out = f"results/clean/{KIND}"; os.makedirs(out, exist_ok=True); R = {}
    with ProcessPoolExecutor(4) as ex:
        if MODE == "dev": R = dict(ex.map(dev, ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]))
        else:
            o = ex.submit(test, "oof"); A = list(ex.map(test, range(3))); o = o.result()
            for p in A[0]: x = A[0][p][1]; R[p] = o | {f"o_{s}": A[s][p][0] for s in range(3)} | dict(y=x.dsoc.to_numpy(), km=x.true_km.to_numpy(), plan=x.dist_km.to_numpy(), veh=x.vehicle_id.to_numpy().astype(str), t=x.start_time.astype(str).to_numpy().astype(str))
    for p, r in R.items():
        np.savez(f"{out}/{p}.npz", **r)
        if KIND == "raw":
            f = f"results/ext_partial_L1/{p}_raw.npz" if MODE == "dev" else f"results/{'zoe' if 'Zoe' in p else 'tesla' if 'Tesla' in p else 'final'}_test/{p}.npz"; q = np.load(f, allow_pickle=True); print(p, "max difference from saved:", {k: float(np.abs(q[k] - r[k]).max()) for k in ("o_0", "o_1", "o_2", "src_lo", "src_hi", "y")})
    print(MODE, KIND, "done", round(time.time() - t0), "s")

"""Extensions IX, R6-R10: forecasts that need retraining. python revise_train.py --inputs=L1"""
import sys, os, copy, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
import final_test as F, zoe_test as Z
from sklearn.model_selection import GroupKFold
E = F.E; OUT = "results/revise"; PT = ("VW_ID3", "CUPRA_Born", "Renault_Zoe")


def targets():
    d = F.new_trips(); r = pd.read_csv("results/tum_trips_raw.csv", parse_dates=["start"]).rename(columns=dict(vehicle="vehicle_id", start="start_time", min="dur"))
    d = d.merge(r[["vehicle_id", "start_time", "dur"]], on=["vehicle_id", "start_time"], validate="1:1")
    z = Z.zoe().reset_index(drop=True); z["dur"] = np.nan
    return {p: (z if "Zoe" in p else d[d.platform == p].sort_values("start_time").reset_index(drop=True)) for p in PT}


def avail(T):
    """a[i]: indices of trips already ended at the start of trip i, in order of their end."""
    s = T.start_time.to_numpy(); e = s + pd.to_timedelta(T.dur.fillna(0), unit="min").to_numpy(); o = np.argsort(e, kind="stable")
    return [o[(e[o] <= s[i]) & (o != i)] for i in range(len(T))]


def online_delayed(net, sc, med, T, lr, steps):
    net = copy.deepcopy(net); X = torch.tensor(sc.transform(T[E.FE].fillna(med)), dtype=torch.float32); y = torch.tensor(T.y_e.to_numpy(), dtype=torch.float32)
    opt = torch.optim.SGD(net.body[2].parameters(), lr=lr); out = np.zeros((len(T), 3)); done = set()
    for i, a in enumerate(avail(T)):
        for j in a:
            if j not in done:
                done.add(j)
                for _ in range(steps): opt.zero_grad(); E.pinball(net(X[j:j+1]), y[j:j+1]).backward(); opt.step()
        with torch.no_grad(): out[i] = np.sort(net(X[i:i+1]).numpy()[0])
    return out * 100 / T.cap_kwh.to_numpy()[:, None]


def change(T, f):
    T = T.copy(); k = np.arange(len(T)) >= len(T) // 2; T.loc[k, "dsoc"] *= f; T["y_e"] = T.dsoc * T.cap_kwh / 100; return T


def full(s):
    torch.set_num_threads(2); net = E._b3_train(E.T, s, *Z.CFG[0])[:3]; R = {}
    for p, T in targets().items():
        t0 = time.perf_counter(); R[p, "o"] = E._b3_online(*net, T, *Z.CFG[1]); R[p, "ms"] = 1e3 * (time.perf_counter() - t0) / len(T)
        if s < 3:
            for f in (1.2, 1.4): R[p, f"x{f}"] = E._b3_online(*net, change(T, f), *Z.CFG[1])
            if "Zoe" not in p: R[p, "delay"] = online_delayed(*net, T, *Z.CFG[1])
    return R


def bev(s, S=None, cfg=None):
    torch.set_num_threads(2); net = E._b3_train(S, s, *cfg[0])[:3]
    return {p: E._b3_online(*net, T, *cfg[1]) for p, T in targets().items()}


def oof(S, cfg):
    q = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        n, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); q[va] = F.quant(n, sc, med, S.iloc[va])
    y = S.dsoc.to_numpy(); return q[:, 0] - y, y - q[:, 2]


def bev_prep(_):
    torch.set_num_threads(2); S = E.T[E.T.platform.isin(["BMW_i3", "Leaf_EV"])].reset_index(drop=True); cfg = E.tune_b3(S); return S, cfg, *oof(S, cfg)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); t0 = time.time(); T = targets()
    with ProcessPoolExecutor(4) as ex:
        b = ex.submit(bev_prep, 0); A = [ex.submit(full, s) for s in range(10)]
        S, cfg, lo, hi = b.result(); print("BEV-only cfg", cfg, len(S), "trips", round(time.time() - t0), "s", flush=True)
        B = [ex.submit(bev, s, S, cfg) for s in range(3)]; A = [a.result() for a in A]; B = [x.result() for x in B]
    for p in PT:
        ref = np.load(f"results/{'zoe_test' if 'Zoe' in p else 'final_test'}/{p}.npz")
        print(p, "max diff from saved seeds 0-2", [float(np.abs(A[s][p, "o"] - ref[f"o_{s}"]).max()) for s in range(3)], "forecast+update ms/trip", round(np.median([a[p, "ms"] for a in A]), 2))
        D = {f"o_{s}": A[s][p, "o"] for s in range(10)} | {f"bev_{s}": B[s][p] for s in range(3)}
        for k in ("x1.2", "x1.4", "delay"): D |= {f"{k}_{s}": A[s][p, k] for s in range(3) if (p, k) in A[s]}
        np.savez(f"{OUT}/{p}.npz", bev_lo=lo, bev_hi=hi, soc0=T[p].soc_start.to_numpy(), veh=T[p].vehicle_id.to_numpy().astype(str), oat=T[p].oat_c.to_numpy(float), dur=T[p].dur.to_numpy(float), t=T[p].start_time.astype(str).to_numpy().astype(str), src_platform=E.T.platform.to_numpy().astype(str), **D)
    print("done", round(time.time() - t0), "s")

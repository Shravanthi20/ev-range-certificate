"""E30, one run (PROTOCOL.md). python final_test.py --inputs=L1 [--smoke]"""
import sys, os, json, time
import numpy as np, pandas as pd, torch
SMOKE = "--smoke" in sys.argv
import experiment as E
from folds import GroupKFold
DROP = ["elev_gain_m", "elev_loss_m", "speed_limit_mean", "share_sl_high", "intersections_per_km", "bus_stops_per_km", "focus_points_per_km"]
E.FE = [f for f in E.FE if f not in DROP]
E.T["elev_gain_m"] = E.T["elev_loss_m"] = 0.0
E.T["e_phys"] = E.physics_kwh(E.T)


def quant(net, sc, med, D):
    with torch.no_grad(): q = net(torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32)).numpy()
    return np.sort(q, 1) * 100 / D.cap_kwh.to_numpy()[:, None]


def new_trips():
    d = pd.read_csv("results/tum_trips_raw.csv", parse_dates=["start"])
    d = d[(d.km >= .5) & d.dsoc.notna() & (d.lost < .1) & (d.soc_lag0.abs() < 120) & (d.soc_lag1.abs() < 120)].sort_values(["vehicle", "start"])
    d["oat_c"] = d.groupby("vehicle").temp.ffill().fillna(E.T.oat_c.median())
    r = np.random.default_rng(30); n = len(d); h = d.start.dt.hour + d.start.dt.minute / 60; y = d.start.dt.dayofyear
    D = pd.DataFrame(dict(platform=np.where(d.vehicle.str.startswith("ID"), "VW_ID3", "CUPRA_Born"), vehicle_id=d.vehicle, start_time=d.start, end_time=d.start + pd.to_timedelta(d["min"], unit="min"), dsoc=d.dsoc,
        true_km=d.km, dist_km=d.km * np.exp(r.normal(0, .05, n)), eta_min=d["min"] * np.exp(r.normal(0, .20, n)), elev_gain_m=0., elev_loss_m=0., soc_start=d.soc0,
        oat_c=d.oat_c, hour_s=np.sin(2*np.pi*h/24), hour_c=np.cos(2*np.pi*h/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365), is_phev=0, mass_kg=1800., cap_kwh=58.))
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = D.dsoc * D.cap_kwh / 100
    return D


if __name__ == "__main__":
    t0 = time.time(); out = "results/smoke_test" if SMOKE else "results/final_test"; os.makedirs(out, exist_ok=True)
    if not SMOKE and os.path.exists(f"{out}/VW_ID3.npz"): sys.exit("E30 was already run")
    if SMOKE: S = E.T[E.T.platform != "BMW_i3"]; Z = E.T[E.T.platform == "BMW_i3"].assign(true_km=lambda d: d.dist_km)
    else: S, Z = E.T, new_trips()
    cfg = E.tune_b3(S); print("cfg", cfg, round(time.time() - t0), "s", flush=True)
    q = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        net, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); q[va] = quant(net, sc, med, S.iloc[va])
    ys = S.dsoc.to_numpy(); nets = [E._b3_train(S, s, *cfg[0]) for s in range(3)]
    for p, Tt in Z.groupby("platform"):
        Tt = Tt.sort_values("start_time").reset_index(drop=True); R = {f"o_{s}": E._b3_online(*nets[s][:3], Tt, *cfg[1]) for s in range(3)}
        np.savez(f"{out}/{p}.npz", y=Tt.dsoc.to_numpy(), veh=Tt.vehicle_id.to_numpy().astype(str), km=Tt.true_km.to_numpy(), oat=Tt.oat_c.to_numpy(float),
                 t=Tt.start_time.astype(str).to_numpy().astype(str), src_lo=q[:, 0] - ys, src_hi=ys - q[:, 2], cfg=str(cfg), **R)
        print(p, len(Tt), "nan", np.isnan(R["o_0"]).sum(), round(time.time() - t0), "s", flush=True)

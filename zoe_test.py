"""E33, one run (PROTOCOL.md). python zoe_test.py --inputs=L1 [--rehearse]"""
import sys, os, ast, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
import final_test as F
E = F.E; REH = "--rehearse" in sys.argv; CFG = ast.literal_eval(str(np.load("results/final_test/VW_ID3.npz")["cfg"]))


def zoe():
    d = pd.read_csv("results/zoe_trips_raw.csv", parse_dates=["start"])
    d = d[(d.km >= .5) & d.dsoc.notna() & (d.lost < .1) & (d.soc_lag0.abs() <= 120) & (d.soc_lag1.abs() <= 120)].sort_values("start")
    r = np.random.default_rng(33); n = len(d); h = d.start.dt.hour + d.start.dt.minute / 60; y = d.start.dt.dayofyear
    D = pd.DataFrame(dict(platform="Renault_Zoe", vehicle_id=d.vehicle, start_time=d.start, end_time=d.start + pd.to_timedelta(d["min"], unit="min"), dsoc=d.dsoc, true_km=d.km, dist_km=d.km * np.exp(r.normal(0, .05, n)),
        eta_min=d["min"] * np.exp(r.normal(0, .20, n)), elev_gain_m=0., elev_loss_m=0., soc_start=d.soc0, oat_c=E.T.oat_c.median(), hour_s=np.sin(2*np.pi*h/24), hour_c=np.cos(2*np.pi*h/24),
        doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365), is_phev=0, mass_kg=1470., cap_kwh=22.))
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = D.dsoc * D.cap_kwh / 100
    return D


def data():
    if REH: Z = F.new_trips(); Z = Z[Z.platform == "VW_ID3"].sort_values("start_time").reset_index(drop=True); return Z.iloc[:250]
    return zoe().reset_index(drop=True)


def seed(s):
    torch.set_num_threads(2); net = E._b3_train(E.T, s, *CFG[0]); return E._b3_online(*net[:3], data(), *CFG[1])


if __name__ == "__main__":
    t0 = time.time(); out = "results/zoe_test/Renault_Zoe.npz"
    if not REH and os.path.exists(out): sys.exit("E33 was already run")
    with ProcessPoolExecutor(3) as ex: O = list(ex.map(seed, range(3)))
    if REH:
        ref = np.load("results/final_test/VW_ID3.npz"); print("rehearsal max difference", [float(np.abs(O[s] - ref[f"o_{s}"][:250]).max()) for s in range(3)], round(time.time() - t0), "s"); z = zoe(); print("Zoe inputs only:", len(z), (z.true_km > 20).sum(), "missing", int(z[["dist_km", "eta_min", "soc_start", "oat_c", "e_phys"]].isna().sum().sum())); sys.exit()
    Z = data(); m = np.load("results/srcmed_TUM.npz"); os.makedirs("results/zoe_test", exist_ok=True)
    np.savez(out, y=Z.dsoc.to_numpy(), km=Z.true_km.to_numpy(), plan=Z.dist_km.to_numpy(), soc0=Z.soc_start.to_numpy(), t=Z.start_time.astype(str).to_numpy().astype(str), src_lo=m["lo"] - m["y"], src_hi=m["y"] - m["hi"], smed=m["med"], **{f"o_{s}": O[s] for s in range(3)}); print("saved", len(Z), round(time.time() - t0), "s")

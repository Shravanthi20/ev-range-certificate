"""PROTOCOL.md, Extensions XVI, F1: forecasts for the ID.3 and the CUPRA Born that learn only from trips that had ended at departure, and one record per type with start, end and start SOC.
python fleet_forecast.py --inputs=L1   ->  results/fleet/<type>.npz"""
import os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
OUT = "results/fleet/"


def seed(s):
    import final_test as F, rwth_test as R, zoe_test as Z; torch.set_num_threads(2); n = F.new_trips(); raw = pd.read_csv("results/tum_trips_raw.csv", parse_dates=["start"]).rename(columns=dict(start="start_time", vehicle="vehicle_id")); n = n.merge(raw[["start_time", "vehicle_id", "min"]], on=["start_time", "vehicle_id"], how="left", validate="1:1"); assert n["min"].notna().all(); n["end_time"] = n.start_time + pd.to_timedelta(n["min"], unit="min")
    net = F.E._b3_train(F.E.T, s, *Z.CFG[0])[:3]; X = {p: n[n.platform == p].sort_values("start_time").reset_index(drop=True) for p in ("VW_ID3", "CUPRA_Born")}; return {p: (R.online(*net, x, *Z.CFG[1]), F.E._b3_online(*net, x, *Z.CFG[1]), x) for p, x in X.items()}


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); L = lambda f: dict(np.load(f)); rd = lambda f, *d: pd.read_csv(f"results/{f}_trips_raw.csv", parse_dates=list(d))
    with ProcessPoolExecutor(3) as ex: O = list(ex.map(seed, range(3)))
    for p in ("VW_ID3", "CUPRA_Born"):
        r = L(f"results/clean/clean/{p}.npz"); x = O[0][p][2]; assert (r["y"] == x.dsoc.to_numpy()).all(); print(p, len(x), "old learning order reproduces the saved forecasts, max difference:", max(float(np.abs(O[s][p][1] - r[f"o_{s}"]).max()) for s in range(3)), "| new order, mean |change| of the upper bound:", round(float(np.mean([np.abs(O[s][p][0] - r[f"o_{s}"])[:, 2].mean() for s in range(3)])), 4))
        np.savez(f"{OUT}{p}.npz", **{k: r[k] for k in ("y", "km", "plan", "veh", "src_lo", "src_hi", "smed")}, soc0=x.soc_start.to_numpy(), start=x.start_time.to_numpy(), end=x.end_time.to_numpy(), **{f"o_{s}": O[s][p][0] for s in range(3)})
    z = rd("zoe", "start"); z = z[(z.km >= .5) & z.dsoc.notna() & (z.lost < .1) & (z.soc_lag0.abs() <= 120) & (z.soc_lag1.abs() <= 120)].sort_values("start"); t = rd("tesla", "start"); t = t[(t.km >= .5) & (t["min"] > 0)].sort_values("start"); a = rd("etron", "start", "end").sort_values("start"); a = a[a.ok]
    for p, d, f in (("Renault_Zoe", z, "clean/clean/Renault_Zoe"), ("Tesla_Model_3", t, "clean/clean/Tesla_Model_3"), ("Audi_e-tron", a, "etron_test/Audi_e-tron")):
        r = L(f"results/{f}.npz"); assert (r["y"] == d.dsoc.to_numpy()).all() and (r["km"] == d.km.to_numpy()).all(), p; st = d.start.to_numpy(); en = d.end.to_numpy() if "end" in d else (d.start + pd.to_timedelta(d["min"], unit="min")).to_numpy(); print(p, len(d), "trips that start before the previous one ends (times only):", int((st[1:] < en[:-1]).sum()))
        en = np.minimum(en, np.r_[st[1:], en[-1:]]); np.savez(f"{OUT}{p}.npz", **{k: r[k] for k in ("y", "km", "plan", "veh", "src_lo", "src_hi", "smed", "o_0", "o_1", "o_2")}, soc0=d.soc0.to_numpy(), start=st, end=en)
    w = rd("rwth", "start", "end").sort_values(["start", "vehicle"]); w = w[w.ok]
    for p in ("Smart_ED", "iMiEV_iOn"): r = L(f"results/rwth_test/{p}.npz"); d = w[w.type == p]; assert (r["y"] == d.dsoc.to_numpy()).all() and (r["start"] == d.start.to_numpy()).all(), p; np.savez(f"{OUT}{p}.npz", **r, soc0=d.soc0.to_numpy())
    d = pd.read_csv("results/drives_raw.csv", parse_dates=["start", "end"]); d["plan"] = d.km * np.exp(np.random.default_rng(35).normal(0, .05, len(d))); d = d[d.ok].sort_values("start").reset_index(drop=True)
    for p in ("LFP01", "NMC01", "NMC02", "NMC03"): r = L(f"results/drives_test/{p}.npz"); x = d[d.type == p]; assert (r["y"] == x.dsoc.to_numpy(float)).all() and (r["km"] == x.km.to_numpy()).all(), p; np.savez(f"{OUT}{p}.npz", **{k: v for k, v in r.items() if k not in ("car", "cfg")}, veh=r["car"], soc0=x.soc0.to_numpy(), plan=x.plan.to_numpy())
    print("done", round(time.time() - t0), "s")

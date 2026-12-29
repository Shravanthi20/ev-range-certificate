"""Main method on the six development types and on all drives of the 79 cars without the plausibility rule. python fleet_extra.py --inputs=L1 -> results/fleet/dev.csv, summary_all.csv"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import certificate as K, events, fleet_core as F, fleet_eval as V
DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]; M = ["OQRNN", "CQRmix", "TCQR", "Constant 0.02, scaled", "Simple", "Main"]


def job(a):
    p, e = a
    if p in DEV: r = dict(np.load(f"results/clean/clean/{p}.npz")); n = len(r["y"]); r |= dict(start=np.arange(n), end=np.arange(n) + .5) if events.TRIP_ORDER else {}
    else:
        d = pd.read_csv("results/drives_raw.csv", parse_dates=["start", "end"]); d["plan"] = d.km * np.exp(np.random.default_rng(35).normal(0, .05, len(d))); d = d.sort_values("start").reset_index(drop=True); x = d[d.type == p]; r = dict(np.load(f"results/drives_test/{p}_all.npz")); assert (r["y"] == x.dsoc.to_numpy(float)).all(); r |= dict(veh=r["car"], plan=x.plan.to_numpy())
    x = F.Rec(r); lim = F.limits(len(x.y)); return [dict(type=p, seed=e, method=m) | V.measures(x, *x.method(e, lim, m), lim) for m in M]


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: A = pd.DataFrame(sum(ex.map(job, [(p, e) for p in DEV + V.D4 for e in range(3)]), []))
    A[A.type.isin(DEV)].to_csv(V.OUT + "dev.csv", index=False); A[~A.type.isin(DEV)].to_csv(V.OUT + "summary_all.csv", index=False); pd.set_option("display.width", 200)
    print(A.groupby(["type", "method"], sort=False)[["cert", "cover", "miss", "over", "lost", "alarm"]].mean().round(3).to_string()); print(A[A.type.isin(DEV)].groupby(["method", "type"])[["cert", "cover", "miss", "over"]].mean().groupby("method").mean().round(3).to_string())
    e = pd.read_csv("results/earned_eval.csv"); e = e[(e.level == "L1") & (e.method == "Earned")].groupby("platform").cert_share.mean(); s = A[(A.method == "Simple") & A.type.isin(DEV)].groupby("type").cert.mean(); print("simple margin against the earlier development run, largest difference:", float((s - e.loc[s.index]).abs().max()))

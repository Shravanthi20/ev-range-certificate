"""E36, one run (PROTOCOL.md, Extensions XV): Audi e-tron, trips of an unseen type.
python etron_test.py --inputs=L1 [--rehearse]   (--rehearse: artificial SOC values, to test the program without seeing a result)"""
import sys, os, time
from concurrent.futures import ProcessPoolExecutor
REH = "--rehearse" in sys.argv
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
import tesla_test as TS
E = TS.E; OUT = "results/etron_rehearsal/" if REH else "results/etron_test/"; CAP = 98.34


def etron():
    d = pd.read_csv("results/etron_trips_raw.csv", parse_dates=["start", "end"]).sort_values("start"); r = np.random.default_rng(36); n = len(d); a, b = r.normal(0, .05, n), r.normal(0, .20, n); h = d.start.dt.hour + d.start.dt.minute / 60; y = d.start.dt.dayofyear
    D = pd.DataFrame(dict(platform="Audi_e-tron", vehicle_id=d.vehicle, start_time=d.start, end_time=d.end, dsoc=d.dsoc, true_km=d.km, dist_km=d.km * np.exp(a), eta_min=d["min"] * np.exp(b), elev_gain_m=0., elev_loss_m=0., soc_start=d.soc0, oat_c=float(E.T.oat_c.median()),
        hour_s=np.sin(2*np.pi*h/24), hour_c=np.cos(2*np.pi*h/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365), is_phev=0, mass_kg=2560., cap_kwh=CAP))[d.ok.to_numpy()].reset_index(drop=True)
    if REH: q = np.random.default_rng(1); D = D.iloc[::5].reset_index(drop=True); D["dsoc"] = np.clip(.25 * D.dist_km * np.exp(q.normal(0, .25, len(D))), -10, 100)
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = D.dsoc * D.cap_kwh / 100; return D


def seed(s):
    torch.set_num_threads(2); return E._b3_online(*E._b3_train(E.T, s, *TS.CFG[0])[:3], etron(), *TS.CFG[1])


def report():
    import review3_eval as V, earned as Q; r = dict(np.load(f"{OUT}Audi_e-tron.npz")); y, km = r["y"], r["km"]; g = V.load(-10); H = Q.spare_table(len(y)); R, C, X = [], [], {}
    for s in range(3):
        for m, (lo, hi) in V.bounds(r, s, g, H, -10).items():
            q = Q.stats(y, hi); cov = (y >= lo) & (y <= hi); w = hi - lo; X[m, s] = np.c_[cov, y > hi, np.maximum(hi - y, 0)]
            R.append(dict(platform="Audi_e-tron", seed=s, method=m, first=q["first"], cert=q["cert_share"], cover=cov.mean(), first20=cov[:20].mean(), miss=q["miss"], lower_miss=(y < lo).mean(), over=q["over"], width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * np.maximum(y - hi, 0)).mean(), alarm=q.get("alarm")))
        for l in V.LEV: q = Q.stats(y, Q.earned(r[f"o_{s}"][:, 2], y, r["src_hi"], fixed=l)[0]); C.append(dict(platform="Audi_e-tron", seed=s, level=l, over=q["over"], cert=q["cert_share"], miss=q["miss"]))
    R, C = pd.DataFrame(R), pd.DataFrame(C); M = R.method.unique(); S = {m: np.mean([X[m, s] for s in range(3)], 0) for m in M}
    wk = pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy(); u, inv = np.unique(wk, return_inverse=True); I = [np.flatnonzero(inv == i) for i in range(len(u))]; rng = np.random.default_rng(0); P = [np.concatenate([I[i] for i in rng.integers(0, len(u), len(u))]) for _ in range(2000)]; W = []
    for bn, (x0, x1) in ({"all": (0, 1e9)} | V.BINS).items():
        k = (km > x0) & (km <= x1); D = {m: S[m] for m in M} | {"Earned - OQRNN": S["Earned"] - S["OQRNN"], "Extension - Earned": S["Extension"] - S["Earned"], "Earned - Constant 0.02": S["Earned"] - S["Constant 0.02"], "Earned - CQRmix": S["Earned"] - S["CQRmix"]}
        for m, z in D.items():
            if not k.any(): continue
            B = np.array([z[i][k[i]].mean(0) if k[i].any() else [np.nan] * 3 for i in P]); W.append(dict(platform="Audi_e-tron", method=m, bin=bn, n=int(k.sum())) | {f"{v}{q}": e for j, v in enumerate(("cover", "miss", "over")) for q, e in (("", z[k].mean(0)[j]), ("_lo", np.nanpercentile(B[:, j], 2.5)), ("_hi", np.nanpercentile(B[:, j], 97.5)))})
    W = pd.DataFrame(W); T = []
    for s in range(3):                                       # equal reserve, equal certified trips, equal miss rate, as in the paper's comparison
        e = R[(R.method == "Earned") & (R.seed == s)].iloc[0]; c = C[C.seed == s].sort_values("over"); T.append(dict(seed=s, over=e.over, cert=e.cert, miss=e.miss, const_cert_at_over=np.interp(e.over, c.over, c.cert)))
    R.to_csv(OUT + "summary.csv", index=False); C.to_csv(OUT + "curve.csv", index=False); W.to_csv(OUT + "ci.csv", index=False)
    f = lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v); print("trips", len(y)); print(R.groupby("method", sort=False).agg(first=("first", f), cert=("cert", "mean"), cover=("cover", "mean"), first20=("first20", "mean"), miss=("miss", "mean"), over=("over", "mean"), winkler=("winkler", "mean")).round(3).to_string()); print(pd.DataFrame(T).round(3).to_string()); print(W[W.method.str.contains(" - ")].drop(columns="platform").round(3).to_string()); print(W[~W.method.str.contains(" - ") & W.bin.isin([">20", "20-50", ">50"])][["method", "bin", "n", "cover", "miss", "over"]].round(3).to_string())


if __name__ == "__main__":
    t0 = time.time(); out = OUT + "Audi_e-tron.npz"; os.makedirs(OUT, exist_ok=True)
    if os.path.exists(out) and not REH: print("E36 was already run; report only"); report(); sys.exit()
    with ProcessPoolExecutor(3) as ex: O = list(ex.map(seed, range(3)))
    Z = etron(); m = np.load("results/clean/clean/Tesla_Model_3.npz"); ref = dict(np.load("results/clean/clean/VW_ID3.npz")); assert all((m[k] == ref[k]).all() for k in ("src_lo", "src_hi", "smed"))
    np.savez(out, y=Z.dsoc.to_numpy(), km=Z.true_km.to_numpy(), plan=Z.dist_km.to_numpy(), veh=Z.vehicle_id.to_numpy().astype(str), t=Z.start_time.astype(str).to_numpy().astype(str), src_lo=m["src_lo"], src_hi=m["src_hi"], smed=m["smed"], **{f"o_{s}": O[s] for s in range(3)}); print("saved", len(Z), round(time.time() - t0), "s"); report(); print(round(time.time() - t0), "s")

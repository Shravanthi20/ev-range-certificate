"""E40, one run (PROTOCOL.md, Extensions XVIII): fleets of 24 kWh Nissan Leaf (My Electric Avenue), each started four times in one year.
python leaf_fleet_test.py --inputs=L1 prepare                                                    forecaster tuned without any Leaf, and its out-of-fold scores -> results/leaf_fleets/source.npz
python leaf_fleet_test.py --inputs=L1 --fleet-trips=<out of leaf_fleet_trips.py> run [--rehearse] [--few] [--with-slow]     forecasts and measures -> results/leaf_fleets/
python leaf_fleet_test.py --inputs=L1 report [--rehearse] [--with-slow]
--rehearse: made-up energy values, to test the program without seeing a result. --with-slow: check that keeps the trips slower than 5 km/h."""
import sys, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import fleet_core as F, fleet_eval as V, audi_fleet_test as A
REH, SLOW = "--rehearse" in sys.argv, "--with-slow" in sys.argv; TRIPS = A.TRIPS; SRC = "results/leaf_fleets/source.npz"; OUT = f"results/leaf_fleets{'_rehearsal' if REH else ''}/"; TAG = "_slow" if SLOW else ""
STARTS = {"2014-10": "2014-10-06", "2015-01": "2015-01-05", "2015-04": "2015-04-06", "2015-07": "2015-07-06"}; WEEKS = 13; SIZES = (10, 30, 100); NTRIP, NALL = 2000, 10000; MASS = 1587.6      # kg, VED table, same model
A.OUT, A.TAG = OUT, TAG


def fleets():
    """trips with the inputs of the forecaster; every car belongs to one fleet of each size; each fleet is started four times"""
    d = pd.read_parquet(TRIPS); r = np.random.default_rng(40); a, b = r.normal(0, .05, len(d)), r.normal(0, .20, len(d)); h = d.start.dt.tz_localize("UTC").dt.tz_convert("Europe/London"); hr = h.dt.hour + h.dt.minute / 60; y = h.dt.dayofyear
    d = d.assign(dist_km=d.km * np.exp(a), eta_min=d["min"] * np.exp(b), hour_s=np.sin(2*np.pi*hr/24), hour_c=np.cos(2*np.pi*hr/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365)); T0 = pd.Timestamp(STARTS["2014-10"]); w = d[d.ok & (d.start >= T0 - pd.Timedelta(days=28)) & (d.start < T0)]; cars = np.random.default_rng(40).permutation(np.sort(w.car.unique()))
    f = {f"{n}-{j + 1:02d}": cars[j * n:(j + 1) * n] for n in SIZES for j in range(len(cars) // n)} | {f"{len(cars)}-01": cars}; d = d if SLOW else d[d.ok]
    if REH: q = np.random.default_rng(1); d = d.assign(kwh=.15 * d.km * np.exp(q.normal(0, .25, len(d))))
    d = d.assign(dsoc=100 * d.kwh / d.cap); X = {}
    for s, t0 in STARTS.items():
        t0 = pd.Timestamp(t0); e = d[(d.start >= t0) & (d.start < t0 + pd.Timedelta(weeks=WEEKS))]
        for k, c in f.items(): X[f"{k}_{s}"] = e[e.car.isin(c)].sort_values(["start", "car"], kind="stable").head(NALL if len(c) == len(cars) else NTRIP).reset_index(drop=True)
    return X


def source():
    import tesla_test as TS
    return TS.E, TS.E.T[TS.E.T.platform != "Leaf_EV"]                            # reduced inputs, five types


def inputs(x):
    E, S = source(); D = pd.DataFrame(dict(platform="Leaf_UK", vehicle_id=x.car, start_time=x.start, end_time=x.end, dsoc=x.dsoc, true_km=x.km, dist_km=x.dist_km, eta_min=x.eta_min, elev_gain_m=0., elev_loss_m=0., soc_start=np.nan, oat_c=float(S.oat_c.median()), hour_s=x.hour_s, hour_c=x.hour_c, doy_s=x.doy_s, doy_c=x.doy_c, is_phev=0, mass_kg=MASS, cap_kwh=x.cap))
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = x.kwh; return D


def prepare():
    import torch; from sklearn.model_selection import GroupKFold; from final_test import quant
    torch.set_num_threads(2); os.environ["SOC_RETUNE"] = "1"; E, S = source(); cfg = E.tune_b3(S); q = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block): net, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); q[va] = quant(net, sc, med, S.iloc[va])
    y = S.dsoc.to_numpy(); np.savez(SRC, src_lo=q[:, 0] - y, src_hi=y - q[:, 2], smed=q[:, 1], cfg=np.array(cfg, float)); print("types", sorted(S.platform.unique()), "trips", len(S), "settings", cfg, "| out-of-fold coverage", round(float(((y >= q[:, 0]) & (y <= q[:, 2])).mean()), 3))


def train(a):
    import torch
    s, cfg = a; torch.set_num_threads(2); E, S = source(); return E._b3_train(S, s, *cfg[0])[:3]


def job(a):
    """one record, one seed: forecasts, bounds, measures"""
    import torch, rwth_test as R
    torch.set_num_threads(1); f, s, x, net, src, cfg = a; D = inputs(x); o = R.online(*net, D, cfg[1][0], int(cfg[1][1])); r = dict(y=x.dsoc.to_numpy(float), km=x.km.to_numpy(float), plan=x.dist_km.to_numpy(), veh=x.car.to_numpy(), start=x.start.to_numpy(), end=x.end.to_numpy(), **{f"o_{e}": o for e in range(3)}, **src); z = F.Rec(r); n = len(z.y); lim = F.limits(n); m = np.arange(n) - z.k; size = int(f.split("-")[0])
    b = dict(fleet=f, size=size, seed=s); M, C = [], []; y = z.y; e_end = z.end[z.order]
    for w in A.METHODS + [("c", l) for l in F.LEV]:
        lo, hi, lev = z.go(0, lim, 1, 1, 0, (w[1], 0., 0.)) if isinstance(w, tuple) else z.method(0, lim, w); q = V.measures(z, lo, hi, lev, lim)
        if isinstance(w, tuple): C.append(b | dict(level=w[1]) | {c: q[c] for c in ("over", "cert", "miss", "lost")}); continue
        un, be = [np.mean(v) for v in zip(*[((~(s0 - hi >= 10) & (s0 - y >= 10)).mean(), ((s0 - hi >= 10) & ~(s0 - y >= 10)).mean()) for s0 in range(15, 45, 5)])]          # start SOC not recorded: 15 to 40 %, as in the earlier tests
        red = lev > .02 + 1e-12; M.append(b | q | dict(method=w, m_mean=m.mean(), m_max=m.max(), breach=A.theorem(y, hi, z.order, z.k, lev, lim) if w in ("Main", "Published extension", "Simple") else 0, unnecessary=un, below=be, days=(e_end[q["first"] - 1] - z.start[0]) / np.timedelta64(1, "D") if np.isfinite(q["first"]) else np.inf, first_reduced=np.flatnonzero(red)[0] + 1 if red.any() else np.inf))
    return M, C, dict(**b, n=n, cars=x.car.nunique(), rate=y.sum() / z.km.sum(), km=z.km.sum(), days=(z.end.max() - z.start.min()) / np.timedelta64(1, "D"), mae=np.abs(y - o[z.idx, 1]).mean()), (f, s, o, r if s == 0 else None)


def report():
    M, D = A.table(); split = lambda d: d.assign(group=d.fleet.str.split("_").str[0], start=d.fleet.str.split("_").str[1]); M, D = split(M), split(D); D.to_csv(f"{OUT}fleets{TAG}.csv", index=False); I = split(pd.read_csv(f"{OUT}records{TAG}.csv")); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50); g = np.random.default_rng(0); W = []
    print("records", I.fleet.nunique(), "| trips per record", I.n.min(), "to", I.n.max(), "| all trips", int(I[I.seed == 0].groupby("size").n.sum().max()), "in the largest size |", I.groupby(["size", "start"]).agg(fleets=("group", "nunique"), trips=("n", "sum"), days=("days", "mean")).assign(trips=lambda d: d.trips // 3).round(1).to_string())
    show = ["cert", "lost", "lost_reduced", "exposed", "breach", "cover", "miss", "over", "severe", "short", "long_miss", "long_cert", "sev_cert", "unnecessary", "below", "reduced", "m_mean", "m_max"]; print(M.replace([np.inf], np.nan).groupby(["size", "method"])[show].mean().round(3).to_string())
    fin = M.assign(ok=np.isfinite(M["first"]), long=np.isfinite(M["long_first"]), sev=np.isfinite(M.sev_first)); print("\nfirst certificate: share of runs, median, largest, median days; certificate for long trips; severity certificate"); print(fin.groupby(["size", "method"]).agg(runs=("ok", "size"), certified=("ok", "mean"), trip=("first", "median"), last=("first", "max"), days=("days", "median"), first_reduced=("first_reduced", "median"), long=("long", "mean"), long_trip=("long_first", "median"), severity=("sev", "mean"), sev_trip=("sev_first", "median")).round(3).to_string())
    num = [c for c in D.columns if c not in ("size", "fleet", "group", "start")]
    for (n, s), d in list(D.groupby(["size", "start"])) + [((n, "all"), d) for n, d in D.groupby("size")]:                          # unit: the fleet, averaged over its starts
        e = d.groupby("group")[num].mean(); P = g.integers(0, len(e), (10000, len(e)))
        for v in num: x = e[v].to_numpy(float); B = np.nanmean(x[P], 1) if len(e) > 4 else np.array([np.nan]); W.append(dict(size=n, start=s, fleets=len(e), records=len(d), value=v, mean=np.nanmean(x), lo=np.percentile(B, 2.5), hi=np.percentile(B, 97.5), above=(d[v] > 1e-12).sum(), below=(d[v] < -1e-12).sum()))
    W = pd.DataFrame(W); W.to_csv(f"{OUT}intervals{TAG}.csv", index=False); keep = ["const_cert", "gain", "need", "km", "km_mix", "more_same_miss", "cert-old", "over-old", "lost-old", "exposed-old", "miss-old", "cert-mix", "over-mix", "miss-mix", "cover-base", "miss-base", "cert-c02", "over-c02", "long_miss-simple", "severe-mix", "severe-base", "unnecessary-c02", "below-c02", "unnecessary-mix"]
    print("\nmain method: differences, mean over the four starts, with 95 % intervals over the fleets (five fleets or more), and in how many records above and below zero"); print(W[(W.start == "all") & W["value"].isin(keep)].round(4).to_string()); print("\nby start"); print(W[(W.start != "all") & W["value"].isin(["gain", "km", "cert-mix", "over-mix", "more_same_miss"])].round(4).to_string())
    o = M[M.method.isin(["Main", "Published extension"])].groupby(["size", "method"]).over.mean().unstack(); print("\nextra reserve of the repaired rule (share):", (o["Main"] / o["Published extension"] - 1).round(4).to_dict()); print("breaches of the theorem on all records:", M.groupby("method").breach.sum().to_dict(), "| certificates lost at a reduced trip:", M[M.method.isin(["Main", "Published extension", "Simple"])].groupby("method").lost_reduced.sum().to_dict())


if __name__ == "__main__":
    t0 = time.time(); [os.makedirs(p, exist_ok=True) for p in (OUT, "results/leaf_fleets")]
    if "prepare" in sys.argv: prepare()
    if "run" in sys.argv:
        if not REH and os.path.exists(f"{OUT}summary{TAG}.csv"): sys.exit("E40 was already run")
        X = fleets(); X = {k: v for k, v in X.items() if k.split("_")[0] in ("10-01", "10-02", "10-03", "10-04", "10-05", "30-01", "100-01") and k.endswith(("2014-10", "2015-04"))} if "--few" in sys.argv else X; q = np.load(SRC); src = {k: q[k] for k in ("src_lo", "src_hi", "smed")}; cfg = q["cfg"].tolist(); print("records", len(X), "trips", sum(map(len, X.values())), "shortest", min(map(len, X.values())), "| cars", len(np.unique(np.concatenate([x.car.unique() for x in X.values()]))), "| last day", max(x.end.max() for x in X.values()), flush=True)
        z = F.Rec({k: np.zeros(3) for k in ("y", "km", "plan", "veh", "src_lo", "src_hi", "smed")} | {f"o_{e}": np.zeros((3, 3)) for e in range(3)} | dict(start=np.arange(3), end=np.arange(3) + .5)); z.method(0, F.limits(3), "Main"); A.theorem(z.y, z.y, z.order, z.k, z.y, F.limits(3))
        with ProcessPoolExecutor(3) as ex: N = list(ex.map(train, [(s, cfg) for s in range(3)]))
        print("trained", round(time.time() - t0), "s", flush=True)
        with ProcessPoolExecutor(8) as ex: B = list(ex.map(job, [(f, s, X[f], N[s], src, cfg) for f in sorted(X, key=lambda f: -len(X[f])) for s in range(3)]))
        for i, n in enumerate(("summary", "curve")): pd.DataFrame(sum((a[i] for a in B), [])).to_csv(f"{OUT}{n}{TAG}.csv", index=False)
        pd.DataFrame([a[2] for a in B]).to_csv(f"{OUT}records{TAG}.csv", index=False)
        for f in X: z = [a[3] for a in B if a[3][0] == f]; r = z[0][3]; np.savez_compressed(f"{OUT}{f}{TAG}.npz", **{k: v for k, v in r.items() if not k.startswith("o_")}, **{f"o_{s}": o for _, s, o, _ in z})
    if "report" in sys.argv: report()
    print(round(time.time() - t0), "s")

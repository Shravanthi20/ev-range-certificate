"""E39, one run (PROTOCOL.md, Extensions XVII): 100 fleets of Audi e-tron and one of 1000 cars.
python audi_fleet_test.py --inputs=L1 --fleet-trips=<out of audi_fleet_trips.py> run [--rehearse] [--with-rises]     forecasts and measures -> results/audi_fleets/
python audi_fleet_test.py --inputs=L1 report [--rehearse] [--with-rises]
--rehearse: made-up SOC values, to test the program without seeing a result. --with-rises: check that keeps the trips in which the SOC rises."""
import sys, os, time, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, numba as nb
import fleet_core as F, fleet_eval as V
REH, RISES = "--rehearse" in sys.argv, "--with-rises" in sys.argv; TRIPS = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fleet-trips=")), None); OUT = f"results/audi_fleets{'_rehearsal' if REH else ''}/"; TAG = "_rises" if RISES else ""
T0, T1 = pd.Timestamp("2020-01-06 06:00"), pd.Timestamp("2020-07-05"); SIZES = ((100, 10), (30, 30), (10, 60)); NTRIP = 2000; CAP, MASS = 83.6, 2560.
METHODS = ["OQRNN", "CQRmix", "TCQR", "Constant 0.02, scaled", "Simple", "Published extension", "Main"]


def fleets(messages=None):
    """trips with the inputs of the forecaster, and the fleet of every car"""
    d = pd.read_parquet(TRIPS); r = np.random.default_rng(39); a, b = r.normal(0, .05, len(d)), r.normal(0, .20, len(d)); h = (d.start - pd.Timedelta(hours=6)); hr = h.dt.hour + h.dt.minute / 60; y = h.dt.dayofyear
    d = d.assign(dist_km=d.km * np.exp(a), eta_min=d["min"] * np.exp(b), hour_s=np.sin(2*np.pi*hr/24), hour_c=np.cos(2*np.pi*hr/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365)); cars = np.load(TRIPS.replace(".parquet", "_eligible.npy")); cars = np.random.default_rng(39).permutation(np.sort(cars)); f = {}; i = 0
    for n, k in SIZES:
        for j in range(k): f[f"{n}-{j + 1:02d}"] = cars[i:i + n]; i += n
    assert i <= len(cars); d = d[(d.fresh if RISES else d.ok) & (d.start >= T0) & (d.start < T1)]
    if REH: q = np.random.default_rng(1); d = d.assign(dsoc=np.round(np.clip(.38 * d.km * np.exp(q.normal(0, .25, len(d))), -10, 100)))
    pick = lambda c, n: d[d.car.isin(c)].sort_values(["start", "car"], kind="stable").head(n).reset_index(drop=True); X = {k: pick(c, NTRIP) for k, c in f.items()}; X["1000-01"] = pick(cars[:1000], 10000); return X


def inputs(x):
    import experiment as E
    D = pd.DataFrame(dict(platform="Audi_e-tron", vehicle_id=x.car, start_time=x.start, end_time=x.end, dsoc=x.dsoc, true_km=x.km, dist_km=x.dist_km, eta_min=x.eta_min, elev_gain_m=0., elev_loss_m=0., soc_start=x.soc0.astype(float), oat_c=float(E.T.oat_c.median()), hour_s=x.hour_s, hour_c=x.hour_c, doy_s=x.doy_s, doy_c=x.doy_c, is_phev=0, mass_kg=MASS, cap_kwh=CAP))
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = D.dsoc * D.cap_kwh / 100; return D


def train(s):
    import torch, tesla_test as TS
    torch.set_num_threads(2); return TS.E._b3_train(TS.E.T, s, *TS.CFG[0])[:3]


@nb.njit(cache=True)
def theorem(y, hi, order, k, lev, lim):
    """breaches of the fleet theorem: once h >= r holds, it must hold, with a certificate after every counted trip, until a trip with the largest margin is missed"""
    n = len(y); S = T = red = nxt = breach = 0; st = np.zeros(n, np.bool_); armed = False
    for q in range(n):
        j = order[q]
        while nxt < n and k[nxt] <= q: st[nxt] = lev[nxt] > .02 + 1e-12; red += st[nxt]; nxt += 1
        red -= st[j]; c = hi[j] < F.CAP; x = y[j] > hi[j]
        if c: S += x; T += 1
        h = lim[T] - S; now = T > 0 and lim[T - 1] >= S
        if x and not st[j]: armed = False
        elif armed and ((c and not now) or h < red): breach += 1
        if now and h >= red: armed = True
    return breach


def job(a):
    """one fleet, one seed: forecasts, bounds, measures"""
    import torch, rwth_test as R, tesla_test as TS
    torch.set_num_threads(1); f, s, x, net, src = a; D = inputs(x); o = R.online(*net, D, *TS.CFG[1]); r = dict(y=x.dsoc.to_numpy(float), km=x.km.to_numpy(float), plan=x.dist_km.to_numpy(), veh=x.car.to_numpy(), start=x.start.to_numpy(), end=x.end.to_numpy(), soc0=x.soc0.to_numpy(float), **{f"o_{e}": o for e in range(3)}, **src); z = F.Rec(r); n = len(z.y); lim = F.limits(n); m = np.arange(n) - z.k; size = int(f.split("-")[0])
    b = dict(fleet=f, size=size, seed=s); M, C = [], []; y = z.y; s0 = r["soc0"][z.idx]; e_end = z.end[z.order]
    for w in METHODS + [("c", l) for l in F.LEV]:
        lo, hi, lev = z.go(0, lim, 1, 1, 0, (w[1], 0., 0.)) if isinstance(w, tuple) else z.method(0, lim, w); q = V.measures(z, lo, hi, lev, lim)
        if isinstance(w, tuple): C.append(b | dict(level=w[1]) | {c: q[c] for c in ("over", "cert", "miss", "lost")}); continue
        go = s0 - hi >= 10; enough = s0 - y >= 10; q |= dict(method=w, m_mean=m.mean(), m_max=m.max(), breach=theorem(y, hi, z.order, z.k, lev, lim) if w in ("Main", "Published extension", "Simple") else 0, unnecessary=(~go & enough).mean(), below=(go & ~enough).mean(), days=(e_end[q["first"] - 1] - z.start[0]) / np.timedelta64(1, "D") if np.isfinite(q["first"]) else np.inf, first_reduced=(np.flatnonzero(lev > .02 + 1e-12)[0] + 1) if (lev > .02 + 1e-12).any() else np.inf); M.append(b | q)
    k = z.km > 20; return M, C, dict(**b, rate=y.sum() / z.km.sum(), km=z.km.sum(), days=(z.end.max() - z.start.min()) / np.timedelta64(1, "D"), mae=np.abs(y - o[z.idx, 1]).mean()), (f, s, o, r if s == 0 else None)


def table():
    M = pd.read_csv(f"{OUT}summary{TAG}.csv"); C = pd.read_csv(f"{OUT}curve{TAG}.csv"); I = pd.read_csv(f"{OUT}records{TAG}.csv"); a = M.replace([np.inf], np.nan).groupby(["size", "fleet", "method"]).mean(numeric_only=True); c = C.groupby(["fleet", "level"])[["over", "cert", "miss"]].mean(); rate = I.groupby("fleet").rate.mean(); L = []
    for (n, f) in a.index.droplevel(2).unique():
        q = lambda m, v: a.loc[(n, f, m), v]; k = V.constant(c.loc[f], q("Main", "over"), q("Main", "cert"), q("Main", "miss")); d = dict(size=n, fleet=f, const_cert=k["cert_same_reserve"], gain=q("Main", "cert") - k["cert_same_reserve"], need=k["need"], km=(k["need"] - q("Main", "over")) / rate[f], km_mix=(q("CQRmix", "over") - q("Main", "over")) / rate[f], more_same_miss=q("Main", "over") / k["reserve_same_miss"] - 1)
        for v in ("cert", "over", "miss", "cover", "lost", "exposed", "lost_reduced", "severe", "long_miss", "long_cert", "unnecessary", "below"):
            for m, t in (("Published extension", "old"), ("CQRmix", "mix"), ("OQRNN", "base"), ("Constant 0.02, scaled", "c02"), ("Simple", "simple")): d[f"{v}-{t}"] = q("Main", v) - q(m, v)
        L.append(d)
    return M, pd.DataFrame(L)


def report():
    M, D = table(); D.to_csv(f"{OUT}fleets{TAG}.csv", index=False); g = np.random.default_rng(0); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50); W = []
    per = M.replace([np.inf], np.nan).groupby(["size", "fleet", "method"]).mean(numeric_only=True).reset_index(); show = ["cert", "lost", "lost_reduced", "exposed", "breach", "cover", "miss", "over", "severe", "short", "long_miss", "long_cert", "sev_cert", "unnecessary", "below", "reduced", "m_mean", "m_max"]
    print(per.groupby(["size", "method"])[show].mean().round(3).to_string()); fin = M.assign(ok=np.isfinite(M["first"]), long=np.isfinite(M["long_first"]), sev=np.isfinite(M.sev_first)); print("\nfirst certificate: share of runs, median trip, 90 % quantile, median days; certificate for long trips; severity certificate"); print(fin.groupby(["size", "method"]).agg(certified=("ok", "mean"), trip=("first", "median"), q90=("first", lambda v: v.quantile(.9)), days=("days", "median"), first_reduced=("first_reduced", "median"), long=("long", "mean"), long_trip=("long_first", "median"), severity=("sev", "mean"), sev_trip=("sev_first", "median")).round(3).to_string())
    for n, d in D.groupby("size"):
        P = g.integers(0, len(d), (10000, len(d)))
        for v in d.columns[2:]: x = d[v].to_numpy(float); B = np.nanmean(x[P], 1) if len(d) > 1 else np.array([np.nan]); W.append(dict(size=n, fleets=len(d), value=v, mean=np.nanmean(x), lo=np.percentile(B, 2.5), hi=np.percentile(B, 97.5), above=(x > 1e-12).sum(), below=(x < -1e-12).sum()))
    W = pd.DataFrame(W); W.to_csv(f"{OUT}intervals{TAG}.csv", index=False); print("\nmain method: differences with 95 % intervals over the fleets, and in how many fleets above and below zero"); print(W[W["value"].isin(["const_cert", "gain", "need", "km", "km_mix", "more_same_miss", "cert-old", "over-old", "lost-old", "exposed-old", "miss-old", "cert-mix", "over-mix", "miss-mix", "cover-base", "miss-base", "cert-c02", "over-c02", "long_miss-simple", "severe-mix", "severe-base", "unnecessary-c02", "below-c02", "unnecessary-mix"])].round(4).to_string())
    print("\nbreaches of the theorem on all records:", M.groupby("method").breach.sum().to_dict(), "| certificates lost at a reduced trip:", M[M.method.isin(["Main", "Published extension", "Simple"])].groupby("method").lost_reduced.sum().to_dict())


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True)
    if "run" in sys.argv:
        if not REH and os.path.exists(f"{OUT}summary{TAG}.csv"): sys.exit("E39 was already run")
        X = fleets(); X = {k: v for k, v in X.items() if k in ("100-01", "100-02", "30-01", "30-02", "30-03", "10-01", "10-02")} if "--few" in sys.argv else X; m = np.load("results/clean/clean/Tesla_Model_3.npz"); src = {k: m[k] for k in ("src_lo", "src_hi", "smed")}; print("fleets", len(X), "trips", sum(map(len, X.values())), "shortest record", min(map(len, X.values())), "| last day", max(x.end.max() for x in X.values()), flush=True); z = F.Rec({k: np.zeros(3) for k in ("y", "km", "plan", "veh", "src_lo", "src_hi", "smed")} | {f"o_{e}": np.zeros((3, 3)) for e in range(3)} | dict(start=np.arange(3), end=np.arange(3) + .5)); z.method(0, F.limits(3), "Main"); theorem(z.y, z.y, z.order, z.k, z.y, F.limits(3))
        with ProcessPoolExecutor(3) as ex: N = list(ex.map(train, range(3)))
        print("trained", round(time.time() - t0), "s", flush=True)
        with ProcessPoolExecutor(8) as ex: A = list(ex.map(job, [(f, s, X[f], N[s], src) for f in sorted(X, key=lambda f: -len(X[f])) for s in range(3)]))
        for i, n in enumerate(("summary", "curve")): pd.DataFrame(sum((a[i] for a in A), [])).to_csv(f"{OUT}{n}{TAG}.csv", index=False)
        pd.DataFrame([a[2] for a in A]).to_csv(f"{OUT}records{TAG}.csv", index=False)
        for f in X: z = [a[3] for a in A if a[3][0] == f]; r = z[0][3]; np.savez_compressed(f"{OUT}{f}{TAG}.npz", **{k: v for k, v in r.items() if not k.startswith("o_")}, **{f"o_{s}": o for _, s, o, _ in z})
    if "report" in sys.argv: report()
    print(round(time.time() - t0), "s")

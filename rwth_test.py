"""E38, one run (PROTOCOL.md): RWTH fleet, trips of two unseen types (6 Smart electric drive, 3 Mitsubishi i-MiEV / Peugeot iOn). Several cars drive at the same time.
python rwth_test.py --inputs=L1 run [--rehearse]      forecasts, saved in results/rwth_test/
python rwth_test.py --inputs=L1 report [--rehearse]   tables
python rwth_test.py --inputs=L1 selftest              the program on the Audi record must give the bounds of E36
--rehearse: made-up SOC values, to test the program without seeing a result."""
import sys, os, time, copy
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
import certificate as K, earned as Q, tesla_test as TS
E = TS.E; REH = "--rehearse" in sys.argv; OUT = "results/rwth_rehearsal/" if REH else "results/rwth_test/"; TYPES = {"Smart_ED": (17.03, 975.), "iMiEV_iOn": (13.98, 1185.)}; G = .01
LEV = [.01, .015, .02, .025, .03, .035, .04, .045, .05, .06, .07, .08, .10, .12, .15]; BINS = {"0.5-5": (0, 5), "5-10": (5, 10), "10-20": (10, 20), "20-50": (20, 50), ">50": (50, 1e9), ">20": (20, 1e9)}
clip = lambda x: np.clip(x, -10, 100); clean = lambda x: clip(np.nan_to_num(x, neginf=-10, posinf=100)); root = lambda m: np.sqrt(2 + np.maximum(m, 0))
METHODS = ["OQRNN", "TCQR", "CQRmix", "PID", "Constant 0.02", "Earned", "Extension", "Own certificate"]


def fleet():
    d = pd.read_csv("results/rwth_trips_raw.csv", parse_dates=["start", "end"]).sort_values(["start", "vehicle"]).reset_index(drop=True); r = np.random.default_rng(38); n = len(d); a, b = r.normal(0, .05, n), r.normal(0, .20, n)      # noise drawn before the selection
    d["temp"] = d.groupby("vehicle").temp.ffill().fillna(float(E.T.oat_c.median())); h = d.start.dt.hour + d.start.dt.minute / 60; y = d.start.dt.dayofyear
    D = pd.DataFrame(dict(platform=d.type, vehicle_id=d.vehicle, start_time=d.start, end_time=d.end, dsoc=d.dsoc, true_km=d.km, dist_km=d.km * np.exp(a), eta_min=d["min"] * np.exp(b), elev_gain_m=0., elev_loss_m=0., soc_start=d.soc0, oat_c=d.temp,
        hour_s=np.sin(2*np.pi*h/24), hour_c=np.cos(2*np.pi*h/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365), is_phev=0, mass_kg=d.type.map({k: v[1] for k, v in TYPES.items()}), cap_kwh=d.type.map({k: v[0] for k, v in TYPES.items()})))[d.ok.to_numpy()].reset_index(drop=True)
    if REH: q = np.random.default_rng(1); D = D.iloc[::5].reset_index(drop=True); D["dsoc"] = np.clip(.8 * D.dist_km * np.exp(q.normal(0, .25, len(D))), -10, 100)
    D["plan_speed"] = D.dist_km / (D.eta_min / 60); D["e_phys"] = E.physics_kwh(D); D["y_e"] = D.dsoc * D.cap_kwh / 100; return D


def ended(start, end):
    """order of the ends, and for each trip the number of trips that had ended when it started"""
    o = np.argsort(end, kind="stable"); return o, np.searchsorted(end[o], start, side="right")


def online(net, sc, med, T, lr, steps):
    """E._b3_online, but an update waits until its trip has ended"""
    net = copy.deepcopy(net); X = torch.tensor(sc.transform(T[E.FE].fillna(med)), dtype=torch.float32); y = torch.tensor(T.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(net.body[2].parameters(), lr=lr); out = np.zeros((len(T), 3)); o, k = ended(T.start_time.to_numpy(), T.end_time.to_numpy()); done = 0
    for i in range(len(T)):
        for j in o[done:k[i]]:
            for _ in range(steps): opt.zero_grad(); E.pinball(net(X[j:j+1]), y[j:j+1]).backward(); opt.step()
        done = max(done, k[i])
        with torch.no_grad(): out[i] = np.sort(net(X[i:i+1]).numpy()[0])
    return out * 100 / T.cap_kwh.to_numpy()[:, None]


def seed(s):
    torch.set_num_threads(2); net = E._b3_train(E.T, s, *TS.CFG[0])[:3]; D = fleet(); return {p: online(*net, D[D.platform == p].reset_index(drop=True), *TS.CFG[1]) for p in TYPES}


class Spare:
    """earned.spare_table without the full table: H[S, T] = further misses the certificate can absorb on the next trip, or -1"""
    def __init__(s, n):
        s.lim = np.zeros(n + 1, int); j = -1
        for t in range(n + 1):
            while K.log_evidence(np.array([j + 1]), t + 1, K.TAU)[0] >= Q.LOG: j += 1
            s.lim[t] = j
    def __getitem__(s, i): return min(max(s.lim[i[1]] - i[0], -1), 12)


def run(o, y, a, b, order, k, H, kind, car=None, grp=None, fixed=None, st=None, ss=None, track=True, low=True):
    """Bounds of one calibrator; everything used before trip i comes from trips that had ended. car: a certificate per car; grp: second certificate per distance group;
    track=False: lower end at the fixed level 0.05, as in longfix2.lower; low=False: upper end only (constant levels)."""
    n = len(y); st = np.ones(n) if st is None else st; ss = np.ones(len(a)) if ss is None else ss; eL, eH = (o[:, 0] - y) / st, (y - o[:, 2]) / st; sL, sH = a / ss, b / ss; sym = kind == "CQRmix"
    if sym: eL = eH = np.maximum(eL, eH); sL = sH = np.maximum(sL, sH)
    al = [.10, .10] if sym else [.05, .05]; lo, hi = np.zeros(n), np.zeros(n); C = {}; done = 0
    for i in range(n):
        for j in order[done:k[i]]:
            if sym: al = [al[0] + G * (.10 - float(not lo[j] <= y[j] <= hi[j]))] * 2
            else: al = [al[0] + G * (.05 - float(y[j] < lo[j])), al[1] + G * (.05 - float(y[j] > hi[j]))]
            if hi[j] < K.CAP:
                for g in [("all", car[j] if car is not None else 0)] + ([("grp", grp[j])] if grp is not None else []): c = C.setdefault(g, [0, 0]); c[0] += int(y[j] > hi[j]); c[1] += 1
        done = max(done, k[i]); w = order[max(0, k[i] - Q.W):k[i]]; q = lambda s, e, v, t: (np.inf if v >= 1 and not t else Q.quantile(s, Q.M0, e[w], 1 - v if t else v, t)); lo[i] = -10 if not low else o[i, 0] - st[i] * q(sL, eL, 1 - (al[0] if track else .05), False)
        if kind == "Earned":
            h = min(H[tuple(C.get(g, (0, 0)))] for g in [("all", car[i] if car is not None else 0)] + ([("grp", grp[i])] if grp is not None else [])); v = fixed if fixed is not None else .02 + .06 * min(max(h, 0) / 4, 1); hi[i] = o[i, 2] + st[i] * q(sH, eH, v, True)
        else: hi[i] = o[i, 2] + st[i] * q(sH, eH, 1 - al[1], False)
        lo[i], hi[i] = clean(lo[i]), clean(hi[i])
    return lo, hi


def bounds(r, s, m):
    o, y, a, b = r[f"o_{s}"], r["y"], r["src_lo"], r["src_hi"]; order, k = ended(r["start"], r["end"]); f = lambda kind, **z: run(o, y, a, b, order, k, Spare(len(y)), kind, **z)
    if m == "OQRNN": return clip(o[:, 0]), clip(o[:, 2])
    if m == "PID":
        pt = K.load("L1")["pid_tail"]; P = [pt(np.r_[e[order], 0.], .05, .1, 0., np.ptp(z))[k] for e, z in ((o[:, 0] - y, a), (y - o[:, 2], b))]; return clean(o[:, 0] - P[0]), clean(o[:, 2] + P[1])
    if isinstance(m, float): return f("Earned", fixed=m, low=False)
    return f(m) if m in ("TCQR", "CQRmix") else f("Earned", **{"Constant 0.02": dict(fixed=.02), "Earned": {}, "Extension": dict(st=root(o[:, 1]), ss=root(r["smed"]), grp=(r["plan"] > 20).astype(int), track=False), "Own certificate": dict(car=r["veh"])}[m])


def job(a):
    p, s, m = a; r = dict(np.load(f"{OUT}{p}.npz")); return p, s, m, *bounds(r, s, m)


def report():
    J = [(p, s, m) for p in TYPES for s in range(3) for m in METHODS + LEV]
    with ProcessPoolExecutor(8) as ex: Z = {z[:3]: z[3:] for z in ex.map(job, J)}
    RR = {p: dict(np.load(f"{OUT}{p}.npz")) for p in TYPES}; R, C, V, W = [], [], [], []
    for p, r in RR.items():
        y, km, veh = r["y"], r["km"], r["veh"]; order, _ = ended(r["start"], r["end"]); X = {}
        for s in range(3):
            for m in METHODS:
                lo, hi = Z[p, s, m]; q = Q.stats(y[order], hi[order]); cov = (y >= lo) & (y <= hi); w = hi - lo; X[m, s] = np.c_[cov, y > hi, np.maximum(hi - y, 0)]
                R.append(dict(platform=p, seed=s, method=m, first=q["first"], cert=q["cert_share"], cover=cov.mean(), first20=cov[:20].mean(), miss=q["miss"], lower_miss=(y < lo).mean(), over=q["over"], width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * np.maximum(y - hi, 0)).mean(), alarm=q["alarm"], end=q["end"], mae=np.abs(y - r[f"o_{s}"][:, 1]).mean()))
                for c in np.unique(veh): k = order[veh[order] == c]; z = Q.stats(y[k], hi[k]); V.append(dict(platform=p, seed=s, method=m, car=c, n=len(k), first=z["first"], end=z["end"], cert=z["cert_share"], cover=cov[k].mean(), miss=z["miss"], over=z["over"]))
            for l in LEV: h = Z[p, s, l][1]; q = Q.stats(y[order], h[order]); C.append(dict(platform=p, seed=s, level=l, over=q["over"], cert=q["cert_share"], miss=q["miss"]))
        S = {m: np.mean([X[m, s] for s in range(3)], 0) for m in METHODS}; wk = pd.to_datetime(pd.Series(r["start"])).dt.strftime("%G%V").to_numpy(); u, inv = np.unique(wk, return_inverse=True); rng = np.random.default_rng(0); pick = rng.integers(0, len(u), (2000, len(u)))
        S |= {f"{a} - {b}": S[a] - S[b] for a, b in (("Earned", "OQRNN"), ("Extension", "Earned"), ("Earned", "Constant 0.02"), ("Earned", "CQRmix"))}
        for bn, (x0, x1) in ({"all": (0, 1e9)} | BINS).items():
            g = (km > x0) & (km <= x1); n = np.bincount(inv, g, len(u))
            for m, z in S.items():
                if not g.any(): continue
                B = np.stack([np.bincount(inv, z[:, j] * g, len(u)) for j in range(3)], 1)[pick].sum(1) / np.where(n[pick].sum(1) > 0, n[pick].sum(1), np.nan)[:, None]
                W.append(dict(platform=p, method=m, bin=bn, n=int(g.sum())) | {f"{v}{q}": e for j, v in enumerate(("cover", "miss", "over")) for q, e in (("", z[g].mean(0)[j]), ("_lo", np.nanpercentile(B[:, j], 2.5)), ("_hi", np.nanpercentile(B[:, j], 97.5)))})
    R, C, V, W = map(pd.DataFrame, (R, C, V, W)); [d.to_csv(f"{OUT}{n}.csv", index=False) for d, n in ((R, "summary"), (C, "curve"), (V, "cars"), (W, "ci"))]; pd.set_option("display.width", 250); f = lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v)
    print(R.groupby(["platform", "method"], sort=False).agg(first=("first", f), cert=("cert", "mean"), cover=("cover", "mean"), first20=("first20", "mean"), miss=("miss", "mean"), over=("over", "mean"), winkler=("winkler", "mean"), alarm=("alarm", "sum"), end=("end", "sum"), mae=("mae", "mean")).round(3).to_string())
    for p in TYPES:
        for s in range(3): e = R[(R.platform == p) & (R.method == "Earned") & (R.seed == s)].iloc[0]; c = C[(C.platform == p) & (C.seed == s)].sort_values("over"); print(p, s, "same reserve", round(e.over, 2), "earned certified", round(e.cert, 3), "constant", round(np.interp(e.over, c.over, c.cert), 3))
    print(C.groupby(["platform", "level"])[["over", "cert", "miss"]].mean().round(3).unstack(0).to_string()); print(W[W.method.str.contains(" - ")].round(3).to_string()); print(W[~W.method.str.contains(" - ") & W.bin.isin([">20", "20-50", ">50"])][["platform", "method", "bin", "n", "cover", "miss", "over"]].round(3).to_string()); v = V[V.n >= 45]
    print("cars with at least 45 trips:", v.car.nunique()); print(v.assign(ever=np.isfinite(v["first"])).groupby("method").agg(runs=("n", "size"), ever=("ever", "mean"), end=("end", "mean"), cert=("cert", "mean"), miss=("miss", "mean"), worst=("miss", "max"), over=("over", "mean")).round(3).to_string()); print(V[V.method.isin(["OQRNN", "Earned", "Own certificate"])].groupby(["car", "method"]).agg(n=("n", "first"), first=("first", f), cert=("cert", "mean"), cover=("cover", "mean"), miss=("miss", "mean"), over=("over", "mean")).round(3).to_string())


def same(a):
    """one method, one seed: this program against the saved E36 program, on the Audi record"""
    import review3_eval as V; s, m = a; r = dict(np.load("results/etron_test/Audi_e-tron.npz")); t = pd.read_csv("results/etron_trips_raw.csv", parse_dates=["start", "end"]); t = t[t.ok].sort_values("start"); r |= dict(start=t.start.to_numpy(), end=t.end.to_numpy()); n = 900; r |= {k: r[k][:n] for k in ("y", "km", "plan", "veh", "start", "end", "o_0", "o_1", "o_2")}
    g = V.load(-10); A = V.bounds(r, s, g, Q.spare_table(n), -10)[m]; B = bounds(r, s, m); return s, m, float(np.abs(A[0] - B[0]).max()), float(np.abs(A[1] - B[1]).max())


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True)
    if "selftest" in sys.argv:
        H = Q.spare_table(700); h = Spare(700); assert all(h[S, T] == H[S, T] for T in range(701) for S in range(0, T + 1, 3)); print("spare misses: same as the table")
        with ProcessPoolExecutor(6) as ex: [print(*z) for z in ex.map(same, [(s, m) for s in (0, 1) for m in METHODS[:-1]])]
    elif "run" in sys.argv:
        if not REH and os.path.exists(f"{OUT}Smart_ED.npz"): sys.exit("E38 was already run")
        with ProcessPoolExecutor(3) as ex: O = list(ex.map(seed, range(3)))
        D = fleet(); m = np.load("results/clean/clean/Tesla_Model_3.npz")
        for p in TYPES: Z = D[D.platform == p]; np.savez(f"{OUT}{p}.npz", y=Z.dsoc.to_numpy(), km=Z.true_km.to_numpy(), plan=Z.dist_km.to_numpy(), veh=Z.vehicle_id.to_numpy().astype(str), start=Z.start_time.to_numpy(), end=Z.end_time.to_numpy(), src_lo=m["src_lo"], src_hi=m["src_hi"], smed=m["smed"], **{f"o_{s}": O[s][p] for s in range(3)}); print("saved", p, len(Z))
    if "report" in sys.argv: report()
    print(round(time.time() - t0), "s")

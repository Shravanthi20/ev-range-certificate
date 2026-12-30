"""PROTOCOL.md, Extensions XXV: checks after a further review. The method and its settings are not changed.
python review5.py --inputs=L1 size | example | local           saved forecasts   -> results/review5/size.csv, example.csv, local.csv
python review5.py --inputs=L1 detour | missing                  networks trained as before, other inputs of the seven types
python review5.py --inputs=L1 --fleet-trips=<Leaf trips> leaf   capacity of the Leaf
python review5.py --inputs=L1 --fleet-trips=<Audi trips> late   late and missing reports, 30 fleets of 30 Audi
python review5.py --inputs=L1 --fleet-trips=<Audi trips> left   trips left out of the Audi fleets"""
import sys, os, time, glob
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, numba as nb
import fleet_core as F, fleet_eval as V
OUT = "results/review5/"; T7 = V.T7; M4 = ["OQRNN", "CQRmix", "Constant 0.02, scaled", "Main"]; FACTORS = (.90, .95, 1., 1.05, 1.10)


# V1 ------------------------------------------------------------------------------------------------------------------
def size_job(a):
    group, f = a; r = dict(np.load(f)); x = F.Rec(r); lim = F.limits(len(x.y)); O = []
    for e in range(3):
        for m in M4: hi = x.method(e, lim, m)[1]; s = np.maximum(x.y - hi, 0); O.append((group, os.path.basename(f)[:-4], e, m, s[s > 0], len(s), float(s[hi < F.CAP].max()), int(((s > 0) & (hi >= F.CAP)).sum())))
    return O


def size():
    J = [("types", f"results/fleet/{p}.npz") for p in T7] + [(f"Audi, {n} cars", f) for n in (10, 30, 100) for f in sorted(glob.glob(f"results/audi_fleets/{n}-*.npz")) if "_rises" not in f] + [(f"Leaf, {n} cars", f) for n in (10, 30, 100) for f in sorted(glob.glob(f"results/leaf_fleets/{n}-*.npz")) if "_slow" not in f]
    with ProcessPoolExecutor(6) as ex: A = sum(ex.map(size_job, J), [])
    D = pd.DataFrame(A, columns=["group", "record", "seed", "method", "s", "n", "top", "full"]); D.loc[D.group == "types", "group"] = D.record; R = []
    for (g, m), d in D.groupby(["group", "method"], sort=False):                                   # all runs of a group together
        s = np.sort(np.concatenate(d.s.to_list())); n = int(d.n.sum()); z = np.r_[np.zeros(n - len(s)), s]; q = lambda v, p: float(np.percentile(v, p)) if len(v) else 0.
        R.append(dict(group=g, method=m, runs=len(d), trips=n, misses=len(s), mean=z.mean(), mean_capped=np.minimum(z, 10).mean(), p95_all=q(z, 95), p99_all=q(z, 99), p95_missed=q(s, 95), p99_missed=q(s, 99), largest=s.max() if len(s) else 0., largest_counted=d.top.max(), missed_full_range=int(d.full.sum()), over10=(z > 10).mean()))
    R = pd.DataFrame(R); R.to_csv(OUT + "size.csv", index=False); print(R.round(4).to_string())


# V3, V5 --------------------------------------------------------------------------------------------------------------
def inputs_job(a):
    import torch, route_errors as Z
    e, case = a; torch.set_num_threads(2); E, online, CFG, X = Z.trips(); net = E._b3_train(E.T, e, *CFG[0])[:3]; O = []
    for i, p in enumerate(T7):
        x = X[p].copy(); r = F.load(p); n = len(x); right = r[f"o_{e}"].copy(); off = np.zeros(n, bool)
        if case.startswith("detour"):
            fd, ft = Z.factors(case, i, x.vehicle_id.to_numpy().astype(str)); off = fd < .7; x["dist_km"] *= fd; x["eta_min"] *= ft; x["plan_speed"] = x.dist_km / (x.eta_min / 60); x["e_phys"] = E.physics_kwh(x)
        else: x["soc_start"] = float(E.T.soc_start.median()); had = x.oat_c.notna().mean(); x["oat_c"] = float(E.T.oat_c.median()); x["e_phys"] = E.physics_kwh(x)
        o = online(*net, x, *CFG[1]); r[f"o_{e}"] = o; r["plan"] = x.dist_km.to_numpy(); s = F.Rec(r); lim = F.limits(n)
        for m in M4:
            lo, hi, lev = s.method(e, lim, m); q = V.measures(s, lo, hi, lev, lim); d = dict(case=case, type=p, seed=e, method=m) | {k: q[k] for k in ("n", "first", "cert", "cover", "miss", "over", "severe")} | dict(mae=float(np.abs(o[:, 1] - r["y"]).mean()))
            if off.any():                                                                          # fallback: the trip with the correct plan, network and scores of the departure
                w = off[s.idx]; z = F.load(p); y = s.y; g = online_twice(net, x, X[p], CFG[1], online)[s.idx]; st = np.sqrt(2 + np.maximum(s.o[e][:, 1], 0)) if m in ("Main", "Constant 0.02, scaled") else np.ones(n); st2 = np.sqrt(2 + np.maximum(g[:, 1], 0)) if m in ("Main", "Constant 0.02, scaled") else np.ones(n)
                h2 = np.clip(g[:, 2] + (hi - s.o[e][:, 2]) / st * st2, -10, 100); s0 = z["soc0"][s.idx]; f = lambda h: dict(miss=(y > h)[w].mean(), severe=(y - h > 5)[w].mean(), over=np.maximum(h - y, 0)[w].mean(), bound=h[w].mean(), below=((s0 - h >= 10) & (s0 - y < 10))[w].mean(), leave=(s0 - h >= 10)[w].mean())
                d |= {f"{k}_departure": v for k, v in f(hi).items()} | {f"{k}_new": v for k, v in f(h2).items()} | dict(n_off=int(w.sum()), stop=((s0 - hi >= 10) & (s0 - h2 < 10))[w].mean(), short_without=((s0 - hi >= 10) & (s0 - y < 10))[w].mean(), short_with=((s0 - hi >= 10) & (s0 - h2 >= 10) & (s0 - y < 10))[w].mean())
            O.append(d)
    print(case, e, "done", flush=True); return O


_G = {}
def online_twice(net, x, x2, cfg, online):
    """second forecast of every trip with the inputs x2, from the network that has learned from the trips as they were planned at departure (x)"""
    key = id(x)
    if key not in _G:
        import copy, torch, rwth_test as R; E = R.E; nt, sc, med = net; nt = copy.deepcopy(nt); T = lambda q: torch.tensor(sc.transform(q[E.FE].fillna(med)), dtype=torch.float32); A, B = T(x), T(x2); y = torch.tensor(x.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(nt.body[2].parameters(), lr=cfg[0]); o, k = R.ended(x.start_time.to_numpy(), x.end_time.to_numpy()); k = np.minimum(k, np.arange(len(x))); done = 0; g = np.zeros((len(x), 3))
        for i in range(len(x)):
            for j in o[done:k[i]]:
                for _ in range(int(cfg[1])): opt.zero_grad(); E.pinball(nt(A[j:j+1]), y[j:j+1]).backward(); opt.step()
            done = max(done, k[i])
            with torch.no_grad(): g[i] = np.sort(nt(B[i:i+1]).numpy()[0])
        _G.clear(); _G[key] = g * 100 / x.cap_kwh.to_numpy()[:, None]
    return _G[key]


def other_inputs(cases, name):
    with ProcessPoolExecutor(3) as ex: D = pd.DataFrame(sum(ex.map(inputs_job, [(e, c) for c in cases for e in range(3)]), []))
    D.to_csv(f"{OUT}{name}.csv", index=False); pd.set_option("display.width", 250); c = [k for k in D.columns if k not in ("case", "type", "seed", "method", "first")]; print(D.groupby(["case", "method"], sort=False)[c].mean().round(4).T.to_string()); print(D[D.method == "Main"].groupby(["case", "type"], sort=False)[["cover", "miss", "cert", "over", "mae"]].mean().round(4).to_string()); print("latest first certificate", D[D.method == "Main"].groupby("case")["first"].max().to_dict())


# V4 ------------------------------------------------------------------------------------------------------------------
def leaf_job(a):
    import leaf_fleet_test as L
    f, s, x, net, src, cfg, c = a; x = x.assign(cap=x.cap * c, dsoc=x.dsoc / c); M, C, i, _ = L.job((f, s, x, net, src, cfg)); return [d | dict(factor=c) for d in M], [d | dict(factor=c) for d in C], i | dict(factor=c)


def leaf():
    import leaf_fleet_test as L; X = {k: v for k, v in L.fleets().items() if k.startswith("10-")}; q = np.load(L.SRC); src = {k: q[k] for k in ("src_lo", "src_hi", "smed")}; cfg = q["cfg"].tolist(); F.Rec  # noqa
    with ProcessPoolExecutor(3) as ex: N = list(ex.map(L.train, [(s, cfg) for s in range(3)]))
    with ProcessPoolExecutor(8) as ex: B = list(ex.map(leaf_job, [(f, s, X[f], N[s], src, cfg, c) for c in FACTORS for f in X for s in range(3)], chunksize=4))
    for i, n in enumerate(("leaf", "leaf_curve")): pd.DataFrame(sum((b[i] for b in B), [])).to_csv(f"{OUT}{n}.csv", index=False)
    pd.DataFrame([b[2] for b in B]).to_csv(OUT + "leaf_records.csv", index=False); leaf_report()


def leaf_report():
    M, C, I = (pd.read_csv(f"{OUT}{n}.csv") for n in ("leaf", "leaf_curve", "leaf_records")); R = []; g = np.random.default_rng(0)
    for c in FACTORS:
        a = M[M.factor == c].groupby(["fleet", "method"])[["cert", "over", "miss", "cover", "severe"]].mean(); k = C[C.factor == c].groupby(["fleet", "level"])[["over", "cert", "miss"]].mean(); D = []
        for f in a.index.levels[0]: m = a.loc[(f, "Main")]; z = V.constant(k.loc[f], m.over, m.cert, m.miss); D.append(dict(group=f[:5], gain=m.cert - z["cert_same_reserve"], saved=1 - m.over / z["need"], extra=m.over / z["reserve_same_miss"] - 1) | m.to_dict() | {f"{v}_{t}": a.loc[(f, n), v] for n, t in (("OQRNN", "base"), ("CQRmix", "mix"), ("Constant 0.02, scaled", "c02")) for v in ("cert", "over", "miss", "cover")})
        D = pd.DataFrame(D).groupby("group").mean(); s = M[(M.factor == c) & (M.method == "Main")]; P = g.integers(0, len(D), (10000, len(D))); ci = lambda v: np.percentile(D[v].to_numpy()[P].mean(1), [2.5, 97.5])
        R.append(dict(factor=c, capacity=19.7 * c, runs=len(s), certified=np.isfinite(s["first"]).sum(), first_min=s["first"].min(), first_median=s["first"].median(), first_max=s["first"].max(), breach=s.breach.sum()) | D.mean().to_dict() | {f"{v}_{t}": x for v in ("gain", "saved") for t, x in zip(("lo", "hi"), ci(v))})
    R = pd.DataFrame(R); R.to_csv(OUT + "leaf_summary.csv", index=False); print(R.round(4).T.to_string())
    o = pd.read_csv("results/leaf_fleets/summary.csv"); o = o[o["size"] == 10].set_index(["fleet", "seed", "method"]); n = M[M.factor == 1].set_index(["fleet", "seed", "method"]).loc[o.index]; print("factor 1 against the saved test, largest difference:", max(float(np.nanmax(np.abs(o[c].replace(np.inf, -1).astype(float) - n[c].replace(np.inf, -1).astype(float)))) for c in ("first", "cert", "over", "miss", "cover")))


# V6 ------------------------------------------------------------------------------------------------------------------
def left():
    import audi_fleet_test as A; T = pd.read_parquet(A.TRIPS); why = np.where(T.ok, "kept", np.where(T.fresh, "rise of the SOC", np.where(T.km / np.maximum(T["min"] / 60, 1e-9) > 130, "faster than 130 km/h", "departure not recorded"))); B = [0, 5, 10, 20, 50, 1e9]; T["bin"] = np.digitize(T.km, B[1:-1], right=True); R = []
    for w in ("kept", "departure not recorded", "rise of the SOC", "faster than 130 km/h", "all"):
        d = T if w == "all" else T[why == w]
        if len(d): h = (d.end - pd.Timedelta(hours=6)).dt.hour; R.append(dict(group=w, trips=len(d), cars=d.car.nunique(), km_q25=d.km.quantile(.25), km_median=d.km.median(), km_q75=d.km.quantile(.75), km_mean=d.km.mean(), long=(d.km > 20).mean(), end_night=((h >= 22) | (h < 6)).mean(), end_day=((h >= 6) & (h < 16)).mean()) | {f"bin{i}": (d.bin == i).mean() for i in range(5)} | {f"month{m}": (d.end.dt.month == m).mean() for m in range(1, 13)})
    R = pd.DataFrame(R); R.to_csv(OUT + "left_out.csv", index=False); print(R.round(3).T.to_string()); a = T.groupby("car").ok.agg(["mean", "size"]); a = a[a["size"] >= 100]["mean"]; print("share of trips kept per car (cars with 100 trips): 5, 50, 95 %", a.quantile([.05, .5, .95]).round(3).tolist())
    W = R.set_index("group").loc["all", [f"bin{i}" for i in range(5)]].to_numpy(float); O = []
    for f in sorted(glob.glob("results/audi_fleets/30-*.npz")):
        if "_rises" in f: continue
        r = dict(np.load(f)); x = F.Rec(r); lim = F.limits(len(x.y)); b = np.digitize(x.km, B[1:-1], right=True)
        for e in range(3):
            for m in M4:
                lo, hi, _ = x.method(e, lim, m); v = dict(miss=x.y > hi, cover=(x.y >= lo) & (x.y <= hi), over=np.maximum(hi - x.y, 0), severe=x.y - hi > 5); O.append(dict(fleet=os.path.basename(f)[:-4], seed=e, method=m) | {k: z.mean() for k, z in v.items()} | {f"{k}_all": sum(W[i] * z[b == i].mean() for i in range(5)) for k, z in v.items()} | {f"miss_bin{i}": v["miss"][b == i].mean() for i in range(5)})
    O = pd.DataFrame(O); O.to_csv(OUT + "left_out_weighted.csv", index=False); print(O.groupby("method").mean(numeric_only=True).round(4).T.to_string())


# V7 ------------------------------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def run_late(y, up, st, sh, order, k, grp, lim, kind, gone, a0):
    """upper bound of the article (kind 0) or of the constant level a0 (kind 1). order, k: order of the reports and reports known at each departure. gone: no report; counted as a miss without a score"""
    n = len(y); hi = np.zeros(n); lev = np.zeros(n); S = np.zeros(3, np.int64); T = np.zeros(3, np.int64); road = np.zeros(3, np.int64); tH = np.zeros(F.W + 1); ring = np.zeros(n); r = m = done = 0
    for i in range(n):
        for q in range(done, k[i]):
            j = order[q]; g = 1 + grp[j]; road[0] -= 1; road[g] -= 1
            if not gone[j]:
                if m == F.W: F.drop(tH, m, ring[r - F.W]); m -= 1
                v = (y[j] - up[j]) / st[j]; F.put(tH, m, v); m += 1; ring[r] = v; r += 1
            if hi[j] < F.CAP: x = 1 if gone[j] or y[j] > hi[j] else 0; S[0] += x; T[0] += 1; S[g] += x; T[g] += 1
        done = max(done, k[i]); g = 1 + grp[i]; h = min(max(lim[T[0]] - S[0], -1) - road[0], max(lim[T[g]] - S[g], -1) - road[g]); a = .02 + .06 * min(max(h, 0) / 4, 1.) if kind == 0 else a0
        hi[i] = min(max(up[i] + st[i] * F.quant(sh, tH, m, 1 - a, True), -10.), 100.); lev[i] = a; road[0] += 1; road[g] += 1
    return hi, lev


def online_late(net, D, cfg, report, gone):
    """rwth_test.online with the time of the report instead of the end; no learning from a trip without a report"""
    import copy, torch, rwth_test as R; E = R.E; nt, sc, med = net; nt = copy.deepcopy(nt); X = torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32); y = torch.tensor(D.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(nt.body[2].parameters(), lr=cfg[0]); o, k = R.ended(D.start_time.to_numpy(), report); k = np.minimum(k, np.arange(len(D))); out = np.zeros((len(D), 3)); done = 0
    for i in range(len(D)):
        for j in o[done:k[i]]:
            if gone[j]: continue
            for _ in range(int(cfg[1])): opt.zero_grad(); E.pinball(nt(X[j:j+1]), y[j:j+1]).backward(); opt.step()
        done = max(done, k[i])
        with torch.no_grad(): out[i] = np.sort(nt(X[i:i+1]).numpy()[0])
    return out * 100 / D.cap_kwh.to_numpy()[:, None]


LATE = ["on time", "all 1 h late", "all 24 h late", "10 % are 24 h late", "1 % never, no rule", "1 % never, counted as a miss after 24 h", "5 % never, no rule", "5 % never, counted as a miss after 24 h"]


def late_job(a):
    import torch, audi_fleet_test as A, tesla_test as TS
    torch.set_num_threads(1); f, s, x, net, src, number = a; D = A.inputs(x); n = len(x); st0, en = x.start.to_numpy(), x.end.to_numpy(); u = np.random.default_rng([45, number]).random(n); sh = np.sort(src["src_hi"] / np.sqrt(2 + np.maximum(src["smed"], 0))); lim = F.limits(n); y = x.dsoc.to_numpy(float); grp = (x.dist_km.to_numpy() > 20).astype(np.int64); H = np.timedelta64(1, "h"); O = []
    for c in LATE:
        rep = en.copy(); gone = np.zeros(n, bool); lost = np.zeros(n, bool)
        if c == "all 1 h late": rep = en + H
        if c == "all 24 h late": rep = en + 24 * H
        if c.startswith("10 %"): rep = np.where(u < .10, en + 24 * H, en)
        if "never" in c:
            lost = u < (.01 if c.startswith("1 %") else .05); rule = "counted" in c; rep = np.where(lost, np.maximum(st0 + 24 * H, en) if rule else np.datetime64("2100-01-01"), en); gone = lost
        o = online_late(net, D, TS.CFG[1], rep, gone); order, k = F.ended(st0, rep); k = np.minimum(k, np.arange(n)); st = np.sqrt(2 + np.maximum(o[:, 1], 0)); yc = np.where(gone, np.inf, y)
        for m, kind in (("Main", 0), ("Constant 0.02, scaled", 1)):
            hi, lev = run_late(y, o[:, 2], st, sh, order, k, grp, lim, kind, gone, .02); info = hi[order] < F.CAP; S, T = np.cumsum((yc > hi)[order] & info), np.cumsum(info); ce = (T > 0) & (lim[np.maximum(T - 1, 0)] >= S); at = np.where(k > 0, ce[np.maximum(k - 1, 0)], False)
            known = int(k.max()); first = ce[:known].argmax() + 1 if ce[:known].any() else np.inf; ok = lev > .02 + 1e-12
            O.append(dict(case=c, fleet=f, seed=s, method=m, first=first, cert=at.mean(), miss=(y > hi).mean(), over=np.maximum(hi - y, 0).mean(), severe=(y - hi > 5).mean(), reduced=ok.mean(), open=(np.arange(n) - k).mean(), lost=int(lost.sum()), breach=int(A.theorem(yc, hi, order, k, lev, lim)) if kind == 0 else 0, largest=float(hi.max())))
        if c == "on time" and s == 0: r = dict(np.load(f"results/audi_fleets/{f}.npz")); z = F.Rec(r).method(0, lim, "Main")[1]; O[-2]["difference"] = max(float(np.abs(o - r["o_0"]).max()), float(np.abs(z - run_late(y, o[:, 2], st, sh, order, k, grp, lim, 0, gone, .02)[0]).max()))
    return O


def late():
    import audi_fleet_test as A; X = {k: v for k, v in A.fleets().items() if k.startswith("30-")}; q = dict(np.load("results/fleet/Audi_e-tron.npz")); src = {k: q[k] for k in ("src_lo", "src_hi", "smed")}
    with ProcessPoolExecutor(3) as ex: N = list(ex.map(A.train, range(3)))
    with ProcessPoolExecutor(8) as ex: O = pd.DataFrame(sum(ex.map(late_job, [(f, s, X[f], N[s], src, i) for i, f in enumerate(X) for s in range(3)]), []))
    O.to_csv(OUT + "late.csv", index=False); print("on time against the saved test, largest difference:", O.difference.max()); g = O.replace(np.inf, np.nan).groupby(["case", "method"], sort=False); print(g[["cert", "miss", "over", "severe", "reduced", "open", "lost", "breach", "largest"]].mean().round(4).join(g["first"].agg(["median", "max", "count"])).to_string())


# V8, V9 --------------------------------------------------------------------------------------------------------------
def local_job(p):
    import certificate as K, events; g = K.load("L1"); r = F.load(p); x = F.Rec(r); lim = F.limits(len(x.y)); O = []; Y = events.Stream(x.y, x.order, x.k)
    for e in range(3):
        o = x.o[e]
        for m, k in (("RECAL", dict(m0=0, aci=False)), ("ACI", dict(m0=0, sym=True)), ("TCQR", {})): lo, hi = g["calib"](o[:, 0], o[:, 2], Y, r["src_lo"], r["src_hi"], **k); q = V.measures(x, lo, hi, np.full(len(lo), .05), lim); O.append(dict(type=p, seed=e, method=m, full20=int((hi[:20] >= 99.999).sum())) | {c: q[c] for c in ("n", "first", "cert", "cover", "first20", "miss", "over", "severe")})
    return O


def local():
    with ProcessPoolExecutor(4) as ex: D = pd.DataFrame(sum(ex.map(local_job, sorted(T7, key=lambda p: p != "Smart_ED")), []))
    D.to_csv(OUT + "local.csv", index=False); five = D[~D.type.isin(["VW_ID3", "CUPRA_Born"])]; print(D.groupby(["type", "method"])[["cover", "miss", "cert", "over", "first20", "full20"]].mean().round(4).to_string()); print("five types\n", five.groupby(["type", "method"]).mean(numeric_only=True).groupby("method").mean().round(4).to_string())
    s = pd.read_csv("results/fleet/summary.csv"); s = s[(s.method == "TCQR") & s.type.isin(T7)].set_index(["type", "seed"]); t = D[D.method == "TCQR"].set_index(["type", "seed"]).loc[s.index]; print("TCQR against the saved test:", float((s[["cover", "miss", "cert", "over"]] - t[["cover", "miss", "cert", "over"]]).abs().max().max()))


def example():
    r = F.load("Tesla_Model_3"); x = F.Rec(r); lim = F.limits(len(x.y)); lo, hi, lev = x.method(0, lim, "Main"); first = F.follow(x.y, hi, x.order, x.k, lev, lim)[1]; s0 = r["soc0"][x.idx]; plan = r["plan"][x.idx]; O = []
    ok = (x.k >= first) & (plan > 20); go = s0 - hi >= 10; m = np.arange(len(x.y)) - x.k
    for what, q in (("charge", np.flatnonzero(ok & ~go)[0]), ("leave", np.flatnonzero(ok & go)[0])): O.append(dict(advice=what, trip=q + 1, start=str(x.start[q])[:10], plan_km=plan[q], km=x.km[q], median=x.o[0][q, 1], upper=x.o[0][q, 2], level=lev[q], bound=hi[q], start_soc=s0[q], need=hi[q] + 10, used=x.y[q], end_soc=s0[q] - x.y[q], open=m[q]))
    D = pd.DataFrame(O); D.to_csv(OUT + "example.csv", index=False); print("first certificate after trip", first); print(D.round(2).T.to_string())


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); a = sys.argv[-1]
    dict(size=size, example=example, local=local, leaf=leaf, leaf_report=leaf_report, left=left, late=late, detour=lambda: other_inputs(["detour on 10 % of trips", "detour on 20 % of trips"], "detour"), missing=lambda: other_inputs(["no start SOC and temperature"], "missing"))[a](); print(round(time.time() - t0), "s")

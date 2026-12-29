"""Extensions IX, R1-R5 (saved forecasts) and R6-R10 (--retrained, after revise_train.py). python revise_eval.py [--retrained]"""
import sys, os, time, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import certificate as K, earned as Q, longfix as LF
from earned_eval import SET
DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]; TEST = ["VW_ID3", "CUPRA_Born", "Renault_Zoe"]
OUT = "results/revise"; LEV = [.01, .015, .02, .025, .03, .035, .04, .045, .05, .06, .07, .08, .10, .12, .15]
clip = lambda x: np.clip(x, -10, 100)


def data(p, g):
    if p in DEV:
        r = dict(g["RAW"][p]); m = g["EXT"][p]["meta"]; r |= dict(km=np.array(m["dist_km"]), oat=np.array(m["oat_c"], float), soc0=np.array(m["soc_start"], float)); f = f"results/srcmed_{p}.npz"
    else:
        r = dict(np.load(f"results/{'zoe_test' if 'Zoe' in p else 'final_test'}/{p}.npz")); f = "results/srcmed_TUM.npz"
        q = np.load(f"{OUT}/{p}.npz") if os.path.exists(f"{OUT}/{p}.npz") else None
        if q is not None: r |= dict(soc0=q["soc0"])
        r.setdefault("veh", np.array(["ZOE1"] * len(r["y"])))
    r["veh"] = np.asarray(r["veh"]).astype(str); r["smed"] = np.load(f)["med"]; r["src_lo"], r["src_hi"] = np.asarray(r["src_lo"]), np.asarray(r["src_hi"])
    return r


def methods(r, s, g, H, only=None):
    o, y, a, b = r[f"o_{s}"], r["y"], r["src_lo"], r["src_hi"]; c = lambda **k: g["calib"](o[:, 0], o[:, 2], y, a, b, **k); T = c()
    M = {"OQRNN": (clip(o[:, 0]), clip(o[:, 2])), "TCQR": T, "Earned": (T[0], Q.earned(o[:, 2], y, b, H, **SET)[0]), "Constant 0.02": (T[0], Q.earned(o[:, 2], y, b, fixed=.02)[0])}
    if only is None:
        M |= {"RECAL": c(m0=0, aci=False), "ACI": c(m0=0, sym=True), "CQRmix": c(sym=True), "PID": g["pid"](r, s, y, .1, False)}
        S = lambda m: np.sqrt(2 + np.maximum(m, 0)); G = (r["km"] > 20).astype(int); ss, st = S(r["smed"]), S(o[:, 1])
        M["Length-aware"] = (T[0], LF.upper(o, y, b, ss, st, H, G))
    return M


def row(y, lo, hi, k=None):
    k = np.ones(len(y), bool) if k is None else k; y, lo, hi = y[k], lo[k], hi[k]
    return dict(n=len(y), cover=((y >= lo) & (y <= hi)).mean(), miss=(y > hi).mean(), severe=(y - hi > 5).mean(), over=np.maximum(hi - y, 0).mean())


def own_gate(hi_b, y, src, H, V):
    """R11: pooled scores, one certificate and one earned level per car."""
    n = len(y); hi = np.zeros(n); e = y - hi_b; S = {v: 0 for v in V}; T = dict(S)
    for i, v in enumerate(V):
        a = SET["a_min"] + (SET["a_max"] - SET["a_min"]) * min(max(H[S[v], T[v]], 0) / SET["need"], 1)
        hi[i] = clip(hi_b[i] + Q.quantile(src, Q.M0, e[max(0, i - Q.W):i], 1 - a, True)); S[v] += y[i] > hi[i]; T[v] += 1
    return hi


def job(p):
    g = K.load("L1"); r = data(p, g); y = r["y"]; n = len(y); H = Q.spare_table(n); km, V = r["km"], r["veh"]; o_ = {k: [] for k in ("curve", "calib", "dist", "car", "loo", "sens", "temp")}
    for s in range(3):
        base = dict(platform=p, seed=s); o = r[f"o_{s}"]; b = r["src_hi"]; M = methods(r, s, g, H); M["Own certificate"] = (M["TCQR"][0], own_gate(o[:, 2], y, b, H, V))
        for a in LEV: h = Q.earned(o[:, 2], y, b, fixed=a)[0]; o_["curve"].append(base | dict(level=a) | Q.stats(y, h))
        o_["curve"].append(base | dict(level=np.nan) | Q.stats(y, M["Earned"][1]))
        for m, (lo, hi) in M.items():
            q = Q.stats(y, hi); o_["calib"].append(base | dict(method=m, **row(y, lo, hi), first20=((y >= lo) & (y <= hi))[:20].mean(), first=q["first"], cert=q["cert_share"]))
            bins = {"0.5-5 km": km <= 5, "5-10 km": (km > 5) & (km <= 10), "10-20 km": (km > 10) & (km <= 20), "20-50 km": (km > 20) & (km <= 50), ">50 km": km > 50, ">20 km": km > 20, "draw >= 10 pp": y >= 10}
            if "soc0" in r: bins["arrival <= 30 %"] = r["soc0"] - o[:, 1] <= 30
            for nm, k in bins.items():
                if k.any(): o_["dist"].append(base | dict(method=m, bin=nm, **row(y, lo, hi, k)))
            if m in ("OQRNN", "TCQR", "Earned", "Constant 0.02", "Own certificate"):
                for v in np.unique(V): k = V == v; q = Q.stats(np.asarray(y)[k], hi[k]); o_["car"].append(base | dict(method=m, car=v, first=q["first"], cert=q["cert_share"], **row(y, lo, hi, k)))
                if p in TEST[:2]:
                    for nm, k in {"< 5 C": r["oat"] < 5, "5-15 C": (r["oat"] >= 5) & (r["oat"] < 15), ">= 15 C": r["oat"] >= 15}.items(): o_["temp"].append(base | dict(method=m, bin=nm, **row(y, lo, hi, k)))
        if p in TEST[:2]:
            for v in np.unique(V):
                k = V != v; z = {a: (r[a][k] if len(np.shape(r[a])) and len(r[a]) == n else r[a]) for a in r}
                for m, (lo, hi) in methods(z, s, g, H, 1).items(): o_["loo"].append(base | dict(method=m, left_out=v, cert=Q.stats(z["y"], hi)["cert_share"], **row(z["y"], lo, hi)))
        m0, w, d, lg = Q.M0, Q.W, K.DELTA, Q.LOG
        for nm, val in [("base", 0), ("a_min", .01), ("a_min", .03), ("a_max", .05), ("a_max", .10), ("need", 2), ("need", 8), ("m0", 10), ("m0", 50), ("W", 100), ("W", 400), ("tau", .05), ("tau", .15), ("delta", .01), ("delta", .10)]:
            S = SET | ({nm: val} if nm in SET else {}); tau = val if nm == "tau" else K.TAU
            if nm == "m0": Q.M0 = val
            if nm == "W": Q.W = val
            if nm == "delta": K.DELTA = val; Q.LOG = np.log(1 / val)
            h = Q.earned(o[:, 2], y, b, Q.spare_table(n, tau) if nm in ("tau", "delta") else H, **S)[0]; q = Q.stats(y, h, tau)
            o_["sens"].append(base | dict(setting=nm, value=val, cover=((y >= M["TCQR"][0]) & (y <= h)).mean(), **{k: q[k] for k in ("first", "cert_share", "miss", "over")}))
            Q.M0, Q.W, K.DELTA, Q.LOG = m0, w, d, lg
    return o_


def flip(d):
    d = np.asarray(d); n = len(d); S = np.array(list(itertools.product((1, -1), repeat=n))) if n <= 14 else np.random.default_rng(0).choice((1, -1), (100000, n)); return float((np.abs(S @ d) >= abs(d.sum()) - 1e-12).mean())


def part1():
    only = "--dev" in sys.argv                                                    # Extensions XXIV: development types again, rows of the test types kept
    with ProcessPoolExecutor(5) as ex: R = list(ex.map(job, DEV if only else DEV + TEST))
    D = {k: pd.DataFrame(sum((x[k] for x in R), [])) for k in R[0]}
    if only: D = {k: pd.concat([d, o[~o.platform.isin(DEV)]], ignore_index=True) if len(d) else o for k, d in D.items() for o in [pd.read_csv(f"{OUT}/{k}.csv")]}
    for k, d in D.items(): d.to_csv(f"{OUT}/{k}.csv", index=False)
    grp = lambda d: d.platform.where(~d.platform.isin(DEV), "Development")
    c = D["curve"].drop(columns="seed").groupby([D["curve"].level.fillna(-1), "platform"]).mean(numeric_only=True)[["over", "cert_share", "miss"]]; res = []
    for p in DEV + TEST:
        z = c.xs(p, level="platform"); e = z.loc[-1]; f = z.drop(index=-1).sort_values("over"); at = lambda q: np.interp(e.over, f.over, f[q])
        i = f.cert_share.idxmax(); res.append(dict(platform=p, over=e.over, cert=e.cert_share, const_cert_same_over=at("cert_share"), miss=e.miss, const_miss_same_over=at("miss"), best_const=i, best_cert=f.cert_share[i], best_over=f.over[i], c02=f.cert_share[.02], o02=f.over[.02], c03=f.cert_share[.03], o03=f.over[.03]))
    res = pd.DataFrame(res); res.to_csv(f"{OUT}/curve_same_reserve.csv", index=False); print("R1\n", res.round(3).to_string())
    x = c.reset_index(); x["g"] = grp(x); print(x.groupby(["g", "level"])[["over", "cert_share", "miss"]].mean().unstack(0).round(3).to_string())
    for k, by in (("calib", ["method"]), ("dist", ["bin", "method"]), ("temp", ["bin", "method"]), ("sens", ["setting", "value"])):
        d = D[k].replace(np.inf, np.nan); d["g"] = grp(d); print(k); print(d.groupby(["g", *by, "platform"]).mean(numeric_only=True).groupby(["g", *by]).mean().drop(columns="seed").round(3).to_string())
    d = D["car"]; d["certd"] = np.isfinite(d["first"]); a = d.groupby(["platform", "car", "method"]).agg(n=("n", "first"), cover=("cover", "mean"), miss=("miss", "mean"), over=("over", "mean"), cert=("cert", "mean"), runs=("certd", "sum")).reset_index()
    print("cars"); print(a[a.platform.isin(TEST)].round(3).to_string()); print(D["loo"].groupby(["platform", "left_out", "method"])[["cover", "miss", "over", "cert"]].mean().unstack().round(3).to_string())
    for nm, q in (("test cars", a.platform.isin(TEST)), ("development vehicles >= 20 trips", a.platform.isin(DEV) & (a.n >= 20))):
        w = a[q].pivot(index="car", columns="method", values=["cover", "miss", "over"]); rng = np.random.default_rng(0)
        for m, b in (("Earned", "OQRNN"), ("Earned", "TCQR"), ("Earned", "Constant 0.02"), ("Own certificate", "Constant 0.02")):
            for v in ("cover", "miss", "over"): d = (w[v, m] - w[v, b]).to_numpy(); B = d[rng.integers(0, len(d), (10000, len(d)))].mean(1); print(nm, len(d), m, "-", b, v, f"{d.mean():+.3f} [{np.percentile(B, 2.5):+.3f}, {np.percentile(B, 97.5):+.3f}] better/higher in {(d > 0).sum()} sign-flip p={flip(d):.4f}")


def rt(p):
    import revise_train as RT
    g = K.load("L1"); r = data(p, g); q = np.load(f"{OUT}/{p}.npz"); y = r["y"]; n = len(y); H = Q.spare_table(n); X = []; Z = []; C = []; t = n // 2
    for s in range(10):
        r[f"o_{s}"] = q[f"o_{s}"]
        for m, (lo, hi) in methods(r, s, g, H, 1).items(): X.append(dict(platform=p, run="ten seeds", seed=s, method=m, cert=Q.stats(y, hi)["cert_share"], first=Q.stats(y, hi)["first"], **row(y, lo, hi)))
    isb = np.isin(q["src_platform"], ["BMW_i3", "Leaf_EV"])
    for nm, pre, a, b in (("BEV-only", "bev", q["bev_lo"], q["bev_hi"]), ("BEV scores only", "o", r["src_lo"][isb], r["src_hi"][isb])):
        for s in range(3):
            z = r | {"src_lo": a, "src_hi": b, f"o_{s}": q[f"{pre}_{s}"]}
            for m, (lo, hi) in methods(z, s, g, H, 1).items(): X.append(dict(platform=p, run=nm, seed=s, method=m, cert=Q.stats(y, hi)["cert_share"], first=Q.stats(y, hi)["first"], **row(y, lo, hi)))
    for f in (1.2, 1.4):
        ys = np.where(np.arange(n) >= t, y * f, y)
        for s in range(3):
            z = r | {"y": ys, f"o_{s}": q[f"x{f}_{s}"]}
            for m, (lo, hi) in methods(z, s, g, H, 1).items():
                _, _, ce, al = K.monitor(ys, hi); e = ys > hi
                Z.append(dict(platform=p, factor=f, seed=s, method=m, before=e[:t].mean(), first50=e[t:t+50].mean(), next50=e[t+50:t+100].mean(), later=e[t+100:].mean(), cert_before=ce[t-1], withdrawn_after=(np.flatnonzero(~ce[t:])[0] + 1) if ce[t-1] and (~ce[t:]).any() else np.nan, alarm=al[t:].any() and not al[:t].any(), cert_end=ce[-1], over_later=np.maximum(hi - ys, 0)[t+100:].mean()))
    if "Zoe" not in p:
        T = pd.DataFrame(dict(start_time=pd.to_datetime(q["t"]), dur=q["dur"])); A = RT.avail(T); late = np.array([i - len(a) for i, a in enumerate(A)]); en = (T.start_time + pd.to_timedelta(T.dur, unit="min")).to_numpy(); order = np.argsort(en, kind="stable")
        print(p, "trips departing before an earlier one ended:", int((late > 0).sum()), "of", n, "max open", late.max(), flush=True)
        for s in range(3):
            o = q[f"delay_{s}"]; e = y - o[:, 2]; hi = np.zeros(n); miss = np.zeros(n)
            for i, a in enumerate(A):
                S = int(miss[a].sum()); a_ = SET["a_min"] + (SET["a_max"] - SET["a_min"]) * min(max(H[S, len(a)], 0) / SET["need"], 1)
                hi[i] = clip(o[i, 2] + Q.quantile(r["src_hi"], Q.M0, e[a[-Q.W:]], 1 - a_, True)); miss[i] = y[i] > hi[i]
            f = Q.stats(y[order], hi[order]); h0 = methods(r, s, g, H, 1)["Earned"][1]; f0 = Q.stats(y, h0)
            C.append(dict(platform=p, seed=s, over=f["over"], miss=f["miss"], cert=f["cert_share"], over0=f0["over"], miss0=f0["miss"], cert0=f0["cert_share"], mean_change=np.abs(hi - h0).mean()))
    return X, Z, C


def cost():
    import torch, copy, revise_train as RT
    torch.set_num_threads(1); E = RT.E; T = RT.targets()["VW_ID3"]; net, sc, med, _ = E._b3_train(E.T, 0, *RT.Z.CFG[0]); X = torch.tensor(sc.transform(T[E.FE].fillna(med)), dtype=torch.float32); ye = torch.tensor(T.y_e.to_numpy(), dtype=torch.float32)
    opt = torch.optim.SGD(net.body[2].parameters(), lr=.01); r = np.load("results/final_test/VW_ID3.npz"); y, hb, src = r["y"], r["o_0"][:, 2], r["src_hi"]; t = {k: [] for k in ("forecast", "update", "margin", "certificate")}; pc = time.perf_counter; LG = np.log(20)
    for i in range(300, 900):
        a = pc()
        with torch.no_grad(): net(X[i:i+1])
        b = pc()
        for _ in range(5): opt.zero_grad(); E.pinball(net(X[i:i+1]), ye[i:i+1]).backward(); opt.step()
        c = pc(); Q.quantile(src, 20, (y - hb)[i-200:i], .95, True); d = pc(); K.log_evidence(np.arange(3, 11), 300, .1) >= LG; f = pc()
        for k, v in zip(t, (b - a, c - b, d - c, f - d)): t[k].append(1e3 * v)
    print("R9 ms per trip (median, 99th pct):", {k: (round(np.median(v), 3), round(np.percentile(v, 99), 3)) for k, v in t.items()}, "parameters", sum(p.numel() for p in net.parameters()), "stored scores", len(src) * 2 + 400, "stored bytes (float32)", 4 * (sum(p.numel() for p in net.parameters()) + len(src) * 2 + 400), "sum median", round(sum(np.median(v) for v in t.values()), 2))


def part2():
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(rt, TEST))
    X, Z, C = (pd.DataFrame(sum((x[i] for x in R), [])) for i in range(3)); X.to_csv(f"{OUT}/retrained.csv", index=False); Z.to_csv(f"{OUT}/change.csv", index=False); C.to_csv(f"{OUT}/delay.csv", index=False)
    a = X.replace(np.inf, np.nan).groupby(["run", "platform", "method"])[["cover", "miss", "over", "cert", "first"]]; print(a.mean().round(3).to_string()); print(a.std()[["cover", "miss", "over", "cert"]].loc["ten seeds"].round(3).to_string())
    print(Z.groupby(["factor", "platform", "method"]).agg(before=("before", "mean"), first50=("first50", "mean"), next50=("next50", "mean"), later=("later", "mean"), cb=("cert_before", "sum"), wd=("withdrawn_after", "count"), wd_med=("withdrawn_after", "median"), alarm=("alarm", "sum"), ce=("cert_end", "sum"), over_later=("over_later", "mean")).round(3).to_string()); print(C.groupby("platform").mean(numeric_only=True).round(3).to_string()); cost()


if __name__ == "__main__": os.makedirs(OUT, exist_ok=True); sys.argv = sys.argv[:1] + ["--inputs=L1"] + sys.argv[1:]; (part2 if "--retrained" in sys.argv else part1)()

"""E35, one run (PROTOCOL.md, Extensions XIII): drives between charges, one battery type left out at a time.
python drives_test.py --inputs=L1 run [--rehearse]     forecasts, saved in results/drives_test/
python drives_test.py --inputs=L1 report [--rehearse]  tables
--rehearse uses artificial SOC values and a tenth of the data, to test the program without seeing a result."""
import sys, os, time, copy, itertools; os.environ["SOC_RETUNE"] = "1"
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
import experiment as E, certificate as K, earned as Q
from sklearn.model_selection import GroupKFold
REH = "--rehearse" in sys.argv; TYPES = ["LFP01", "NMC01", "NMC02", "NMC03"]; OUT = "results/drives_rehearsal/" if REH else "results/drives_test/"; ALL = "--all" in sys.argv; TAG = "_all" if ALL else ""
E.FE = ["dist_km", "soc_start", "oat_c", "hour_s", "hour_c", "doy_s", "doy_c", "cap_kwh"]; G = .01; LEV = [.01, .015, .02, .025, .03, .035, .04, .045, .05, .06, .07, .08, .10, .12, .15]
clip = lambda x: np.clip(x, -10, 100)


def data():
    d = pd.read_csv("results/drives_raw.csv", parse_dates=["start", "end"]); d["dist_km"] = d.km * np.exp(np.random.default_rng(35).normal(0, .05, len(d)))      # noise drawn before the rule is applied
    if not ALL: d = d[d.ok]
    h = d.start.dt.hour + d.start.dt.minute / 60; y = d.start.dt.dayofyear; s = lambda f, x, n: f(2 * np.pi * x / n)
    d = d.assign(platform=d.type, vehicle_id=d.car, start_time=d.start, soc_start=d.soc0, oat_c=d.temp, hour_s=s(np.sin, h, 24), hour_c=s(np.cos, h, 24), doy_s=s(np.sin, y, 365), doy_c=s(np.cos, y, 365), y_e=d.dsoc * d.cap_kwh / 100)
    d["block"] = d.car + "_" + d.start.dt.strftime("%G%V")
    if REH: r = np.random.default_rng(1); d = d.iloc[::10].copy(); d["dsoc"] = clip(.3 * d.dist_km * np.exp(r.normal(0, .15, len(d)))); d["y_e"] = d.dsoc * d.cap_kwh / 100
    return d.sort_values("start").reset_index(drop=True)


def ended(T):
    """order of the ends, and for each drive the number of drives that had ended when it started"""
    e = T.end.to_numpy(); o = np.argsort(e, kind="stable"); return o, np.searchsorted(e[o], T.start.to_numpy(), side="right")


def online(net, sc, med, T, lr, steps):
    net = copy.deepcopy(net); X = torch.tensor(sc.transform(T[E.FE].fillna(med)), dtype=torch.float32); y = torch.tensor(T.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(net.body[2].parameters(), lr=lr); out = np.zeros((len(T), 3)); o, k = ended(T); done = 0
    for i in range(len(T)):
        for j in o[done:k[i]]:
            for _ in range(steps): opt.zero_grad(); E.pinball(net(X[j:j+1]), y[j:j+1]).backward(); opt.step()
        done = max(done, k[i])
        with torch.no_grad(): out[i] = np.sort(net(X[i:i+1]).numpy()[0])
    return out * 100 / T.cap_kwh.to_numpy()[:, None]


def fold(p):
    torch.set_num_threads(2); D = data(); S = D[D.platform != p].reset_index(drop=True); T = D[D.platform == p].reset_index(drop=True); cfg = E.tune_b3(S); q = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        n, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0]); V = S.iloc[va]
        with torch.no_grad(): q[va] = np.sort(n(torch.tensor(sc.transform(V[E.FE].fillna(med)), dtype=torch.float32)).numpy(), 1) * 100 / V.cap_kwh.to_numpy()[:, None]
    ys = S.dsoc.to_numpy(); os.makedirs(OUT, exist_ok=True)
    np.savez(f"{OUT}{p}{TAG}.npz", y=T.dsoc.to_numpy(float), km=T.km.to_numpy(), car=T.car.to_numpy().astype(str), start=T.start.to_numpy(), end=T.end.to_numpy(), src_lo=q[:, 0] - ys, src_hi=ys - q[:, 2], smed=q[:, 1], cfg=str(cfg), **{f"o_{s}": online(*E._b3_train(S, s, *cfg[0])[:3], T, *cfg[1]) for s in range(3)}); return p, cfg, len(S), len(T)


def quant(src, m0, tgt, lev, top):                                            # as earned.quantile; top=False puts the coming drive at +inf
    if lev >= 1 and not top: return np.inf
    if len(src): return Q.quantile(src, m0, tgt, lev, top)
    s = np.sort(tgt); j = np.searchsorted(np.arange(1, len(s) + 1) / (len(s) + 1), lev - 1e-12); return s[j] if j < len(s) else np.inf


def run(o, y, a, b, order, k, H, kind, car=None, fixed=None, st=None, ss=None):
    """Bounds of one calibrator; everything used before drive i comes from drives that had ended. car: own certificate per car."""
    n = len(y); st = np.ones(n) if st is None else st; ss = np.ones(len(a)) if ss is None else ss; eL, eH = (o[:, 0] - y) / st, (y - o[:, 2]) / st; sL, sH = a / ss, b / ss
    if kind in ("CQRmix", "ACI"): eL = eH = np.maximum(eL, eH); sL = sH = np.maximum(sL, sH)
    m0 = 0 if kind in ("RECAL", "ACI") else Q.M0; sym = kind in ("CQRmix", "ACI"); al = [.10, .10] if sym else [.05, .05]; lo, hi = np.zeros(n), np.zeros(n); C = {}; done = 0
    for i in range(n):
        for j in order[done:k[i]]:
            if kind != "RECAL":
                if sym: al = [al[0] + G * (.10 - float(not lo[j] <= y[j] <= hi[j]))] * 2
                else: al = [al[0] + G * (.05 - float(y[j] < lo[j])), al[1] + G * (.05 - float(y[j] > hi[j]))]
            c = C.setdefault(car[j] if car is not None else 0, [0, 0])
            if hi[j] < K.CAP: c[0] += y[j] > hi[j]; c[1] += 1
        done = max(done, k[i]); w = order[max(0, k[i] - Q.W):k[i]]; q = lambda s, e, v, t: quant(s[:0] if m0 == 0 else s, m0, e[w], 1 - v, t) if (m0 or len(w)) else np.inf
        lo[i] = o[i, 0] - st[i] * q(sL, eL, al[0], False)
        if kind in ("Earned", "Constant"):
            c = C.get(car[i] if car is not None else 0, [0, 0]); v = fixed if fixed is not None else .02 + .06 * min(max(H[int(c[0]), c[1]], 0) / 4, 1); hi[i] = o[i, 2] + st[i] * q(sH, eH, v, True)
        else: hi[i] = o[i, 2] + st[i] * q(sH, eH, al[1], False)
        lo[i], hi[i] = clip(np.nan_to_num(lo[i], neginf=-10, posinf=100)), clip(np.nan_to_num(hi[i], neginf=-10, posinf=100))
    return lo, hi


def load_pid(): r = open("revision.py", encoding="utf8").read(); g = K.load("L1"); return g["pid_tail"]


def methods(r, s, pt):
    o, y, a, b = r[f"o_{s}"], r["y"], r["src_lo"], r["src_hi"]; T = pd.DataFrame(dict(start=r["start"], end=r["end"])); order, k = ended(T); H = Q.spare_table(len(y)); f = lambda kind, **z: run(o, y, a, b, order, k, H, kind, **z); sq = lambda m: np.sqrt(2 + np.maximum(m, 0))
    M = {"OQRNN": (clip(o[:, 0]), clip(o[:, 2]))} | {m: f(m) for m in ("RECAL", "ACI", "CQRmix", "TCQR")}; P = []
    for e, z in ((o[:, 0] - y, a), (y - o[:, 2], b)): P.append(pt(np.r_[e[order], 0.], .05, .1, 0., np.ptp(z))[k])
    M["Conformal PID"] = (clip(np.nan_to_num(o[:, 0] - P[0], neginf=-10, posinf=100)), clip(np.nan_to_num(o[:, 2] + P[1], neginf=-10, posinf=100)))
    M["Constant 0.02"] = f("Constant", fixed=.02); M["Earned"] = f("Earned"); M["Extension"] = f("Earned", st=sq(o[:, 1]), ss=sq(r["smed"])); M["Own certificate"] = f("Earned", car=r["car"]); return M, order, f


def job(a):
    p, s = a; r = dict(np.load(f"{OUT}{p}{TAG}.npz")); y = r["y"]; M, order, f = methods(r, s, load_pid()); R, C, V = [], [], []; X = {}
    for m, (lo, hi) in M.items():
        q = Q.stats(y[order], hi[order]); cov = (y >= lo) & (y <= hi); w = hi - lo; X[m] = np.c_[cov, y > hi, np.maximum(hi - y, 0)]; g = r["km"] > 200
        R.append(dict(type=p, seed=s, method=m, first=q["first"], cert=q["cert_share"], cover=cov.mean(), first20=cov[:20].mean(), miss=q["miss"], severe=q["sev"], over=q["over"], width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * np.maximum(y - hi, 0)).mean(), alarm=q["alarm"], cover200=cov[g].mean(), miss200=(y > hi)[g].mean(), nobound=(hi >= K.CAP).mean(), mae=np.abs(y - r[f"o_{s}"][:, 1]).mean()))
        for c in np.unique(r["car"]):
            k = order[r["car"][order] == c]; z = Q.stats(y[k], hi[k]); V.append(dict(type=p, seed=s, method=m, car=c, n=len(k), first=z["first"], end=z["end"], cert=z["cert_share"], cover=cov[k].mean(), miss=z["miss"], over=z["over"]))
    for l in LEV: h = f("Constant", fixed=l)[1]; q = Q.stats(y[order], h[order]); C.append(dict(type=p, seed=s, level=l, over=q["over"], cert=q["cert_share"], miss=q["miss"]))
    return R, C, V, (p, r["car"], X)


if __name__ == "__main__":
    t0 = time.time()
    if "run" in sys.argv:
        if not REH and os.path.exists(f"{OUT}NMC03{TAG}.npz"): sys.exit("E35 was already run")
        with ProcessPoolExecutor(4) as ex:
            for z in ex.map(fold, TYPES): print(*z, flush=True)
        print("done", round(time.time() - t0), "s"); sys.exit()
    with ProcessPoolExecutor(6) as ex: Z = list(ex.map(job, [(p, s) for p in TYPES for s in range(3)]))
    R, C, V = (pd.DataFrame(sum((z[i] for z in Z), [])) for i in range(3)); [d.to_csv(f"{OUT}{n}{TAG}.csv", index=False) for d, n in ((R, "summary"), (C, "curve"), (V, "cars"))]
    ff = lambda x: "/".join("-" if np.isinf(i) else str(int(i)) for i in x); a = R.groupby(["type", "method"], sort=False).mean(numeric_only=True).drop(columns=["seed", "first"]); a.insert(0, "first", R.groupby(["type", "method"])["first"].apply(ff)); pd.set_option("display.width", 250); print(a.round(3).to_string())
    f = C.groupby(["type", "level"]).mean(numeric_only=True).drop(columns="seed"); print(f.round(3).unstack(0).to_string()); O = []
    for p in TYPES:
        c = f.loc[p].sort_values("over"); m = f.loc[p].sort_values("miss")
        for n in ("Earned", "Extension", "CQRmix", "TCQR", "Conformal PID"): e = a.loc[(p, n)]; O.append(dict(type=p, method=n, over=e.over, cert=e.cert, const_cert=np.interp(e.over, c.over, c.cert), miss=e.miss, const_miss=np.interp(e.over, c.over, c.miss), more_reserve_same_miss=e.over / np.interp(e.miss, m.miss, m.over) - 1))
    O = pd.DataFrame(O); O.to_csv(f"{OUT}tradeoff{TAG}.csv", index=False); print("P2\n", O.round(3).to_string()); rng = np.random.default_rng(0); W = []
    for p in TYPES:
        X = [z[3] for z in Z if z[3][0] == p]; car = X[0][1]; u, i = np.unique(car, return_inverse=True); n = np.bincount(i); pick = rng.integers(0, len(u), (2000, len(u)))
        for m, b in [("Earned", x) for x in ("OQRNN", "CQRmix", "TCQR", "Conformal PID", "Constant 0.02")] + [("Extension", "Earned"), ("Extension", "OQRNN")]:
            D = np.mean([x[2][m] - x[2][b] for x in X], 0); S = np.stack([np.bincount(i, D[:, j]) for j in range(3)], 1); B = S[pick].sum(1) / n[pick].sum(1)[:, None]
            for j, v in enumerate(("cover", "miss", "over")): W.append(dict(type=p, a=m, b=b, v=v, d=D[:, j].mean(), lo=np.percentile(B[:, j], 2.5), hi=np.percentile(B[:, j], 97.5)))
    W = pd.DataFrame(W); W.to_csv(f"{OUT}ci{TAG}.csv", index=False); print("P3\n", W.round(3).to_string()); v = V[V.n >= 45]; v = v.assign(any=np.isfinite(v["first"])); print("P4 cars with at least 45 drives:", v.car.nunique()); print(v.groupby("method").agg(runs=("n", "size"), ever=("any", "mean"), at_end=("end", "mean"), share=("cert", "mean"), miss=("miss", "mean"), worst_miss=("miss", "max"), over=("over", "mean")).round(3).to_string()); print(v[v.method.isin(["Earned", "Own certificate"])].groupby(["type", "method"]).agg(runs=("n", "size"), ever=("any", "mean"), at_end=("end", "mean"), share=("cert", "mean"), miss=("miss", "mean")).round(3).to_string()); print("done", round(time.time() - t0), "s")

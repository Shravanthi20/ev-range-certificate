"""PROTOCOL.md, Extensions XVI: F1, F2, F3, F6, F7 and F8 on the seven test types. The first run also held the four battery types of the withdrawn study (D4 = LFP01, NMC01, NMC02, NMC03).
python fleet_eval.py --inputs=L1   ->  results/fleet/{summary,curve,schedules,departure,cold,cars,distance}.csv"""
import time, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import certificate as K, fleet_core as F

T7 = ["VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3", "Audi_e-tron", "Smart_ED", "iMiEV_iOn"]; D4 = []; ALL = T7 + D4; OUT = "results/fleet/"
METHODS = ["OQRNN", "PID", "CQRmix", "TCQR", "Constant 0.02", "Constant 0.02, scaled", "Published", "Simple", "Published extension", "Main", "Main, per car"]; SCALE, SLIM = 10., .05


def severity(score, info, limit=SLIM):
    """severity certificate after each ended trip: evidence with the product of 1 - b * score"""
    A = np.cumsum(np.where(info[:, None], np.log1p(-np.outer(score, F.B)) - np.log1p(-F.B * limit), 0), 0); m = A.max(1); return m + np.log(np.exp(A - m[:, None]).mean(1)) >= F.LOG


def pid(x, e, pt):
    o, y = x.o[e], x.y; P = [pt(np.r_[v[x.order], 0.], .05, .1, 0., np.ptp(z))[x.k] for v, z in ((o[:, 0] - y, x.r["src_lo"]), (y - o[:, 2], x.r["src_hi"]))]; c = lambda v: np.clip(np.nan_to_num(v, neginf=-10, posinf=100), -10, 100); return c(o[:, 0] - P[0]), c(o[:, 2] + P[1]), np.full(len(y), .05)


def measures(x, lo, hi, lev, lim):
    y = x.y; o = x.order; cert, first, lost, lostred, bare = F.follow(y, hi, o, x.k, lev, lim); e = np.maximum(y - hi, 0); over = np.maximum(hi - y, 0); cov = (y >= lo) & (y <= hi); w = hi - lo; sc = np.minimum(e / SCALE, 1); s = severity(sc[o], hi[o] < F.CAP); L = x.grp == 1; ms = e[e > 0]; _, _, _, al = K.monitor(y[o], hi[o]); d = {}
    if L.any() and not L.all():
        q = o[L[o]]; S, T = np.cumsum((y[q] > hi[q]) & (hi[q] < F.CAP)), np.cumsum(hi[q] < F.CAP); c = (T > 0) & (lim[np.maximum(T - 1, 0)] >= S); d = dict(n_long=int(L.sum()), long_miss=(e > 0)[L].mean(), long_cover=cov[L].mean(), long_over=over[L].mean(), short_miss=(e > 0)[~L].mean(), short_over=over[~L].mean(), long_first=c.argmax() + 1 if c.any() else np.inf, long_cert=c.mean())
    return dict(n=len(y), first=first or np.inf, cert=cert.mean(), end=bool(cert[-1]), lost=lost, lost_reduced=lostred, exposed=bare / max(cert.sum(), 1), cover=cov.mean(), first20=cov[:20].mean(), miss=(e > 0).mean(), over=over.mean(), width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * e).mean(), alarm=bool(al.any()),
                severe=(e > 5).mean(), severe10=(e > 10).mean(), short=e.mean(), short95=np.percentile(ms, 95) if len(ms) else 0., score=sc.mean(), sev_first=s.argmax() + 1 if s.any() else np.inf, sev_cert=s.mean(), reduced=(lev > .02 + 1e-12).mean(), level=lev.mean()) | d


def job(a):
    p, e = a; r = F.load(p); x = F.Rec(r); n = len(x.y); lim = F.limits(n); pt = K.load("L1")["pid_tail"]; b = dict(type=p, seed=e); R, C, S, D, Z, V, Q = [], [], [], [], [], [], []; X = {}
    for m in METHODS: X[m] = pid(x, e, pt) if m == "PID" else x.method(e, lim, m); R.append(b | dict(method=m) | measures(x, *X[m], lim))
    for ext, l in itertools.product((0, 1), F.LEV): v = x.go(e, lim, 1, ext, 0, (l, 0, 0)); X["c", ext, l] = v; q = measures(x, *v, lim); C.append(b | dict(scaled=ext, level=l) | {c: q[c] for c in ("over", "cert", "miss", "lost", "severe", "short", "first", "sev_cert")} | ({"long_miss": q["long_miss"], "long_cert": q["long_cert"]} if "long_miss" in q else {}))
    for n0, l in itertools.product((100, 150), F.LEV[(F.LEV >= .03) & (F.LEV <= .10)]): q = measures(x, *x.go(e, lim, 4, 1, 0, (.02, l, n0)), lim); S.append(b | dict(schedule=f"{n0} trips", level=l) | {c: q[c] for c in ("over", "cert", "miss", "lost", "severe", "exposed")})
    q = measures(x, *x.go(e, lim, 5, 1, 1), lim); S.append(b | dict(schedule="on/off", level=.08) | {c: q[c] for c in ("over", "cert", "miss", "lost", "severe", "exposed")})
    y = x.y; s0 = r["soc0"][x.idx]                                              # F7: departure decisions
    for m in ("OQRNN", "CQRmix", "TCQR", "Constant 0.02, scaled", "Simple", "Main") + tuple(("c", 1, l) for l in F.LEV):
        hi = X[m][1]
        for R0, st in itertools.product((5, 10, 15), ["recorded"] + (list(range(15, 45, 5)) if p in T7 else list(range(50, 110, 10)))):
            c = s0 if st == "recorded" else float(st); go = c - hi >= R0; enough = c - y >= R0; D.append(b | dict(method=m if isinstance(m, str) else f"constant {m[2]}", reserve=R0, start=st, unnecessary=(~go & enough).mean(), charge=(~go).mean(), below=(go & ~enough).mean(), shortfall=(R0 - c + y)[go & ~enough].mean() if (go & ~enough).any() else 0., needed=(~enough).mean()))
    t0 = x.start[n // 2]; w = (x.start >= t0) & (x.start < t0 + np.timedelta64(28, "D")); x2 = F.Rec(r); x2.y = np.where(w, 1.2 * y, y)          # F8: cold spell
    for m in ("OQRNN", "CQRmix", "TCQR", "Constant 0.02, scaled", "Published", "Simple", "Published extension", "Main"): v = x2.method(e, lim, m); q = measures(x2, *v, lim); f0 = measures(x, *X[m], lim); Z.append(b | dict(method=m, trips=int(w.sum()), lost=q["lost"], lost_before=f0["lost"], cert=q["cert"], cert_before=f0["cert"], miss_spell=(x2.y > v[1])[w].mean(), miss_spell_before=(y > X[m][1])[w].mean(), miss=q["miss"], over=q["over"], exposed=q["exposed"], severe=q["severe"], end=q["end"]))
    names = r["veh"][x.idx]
    for m in ("OQRNN", "CQRmix", "Constant 0.02, scaled", "Simple", "Main", "Main, per car"):
        lo, hi, _ = X[m]
        for c in np.unique(names): o = x.order[names[x.order] == c]; ms = y[o] > hi[o]; S1, T1 = np.cumsum(ms & (hi[o] < F.CAP)), np.cumsum(hi[o] < F.CAP); ce = (T1 > 0) & (lim[np.maximum(T1 - 1, 0)] >= S1); V.append(b | dict(method=m, car=c, n=len(o), first=ce.argmax() + 1 if ce.any() else np.inf, end=bool(ce[-1]), cert=ce.mean(), cover=((y >= lo) & (y <= hi))[o].mean(), miss=ms.mean(), over=np.maximum(hi - y, 0)[o].mean(), severe=(y - hi > 5)[o].mean()))
    for m in METHODS:
        lo, hi, _ = X[m]
        for nm, (u, v) in {"0.5-5": (0, 5), "5-10": (5, 10), "10-20": (10, 20), "20-50": (20, 50), ">50": (50, 1e9), ">20": (20, 1e9), "all": (0, 1e9)}.items():
            g = (x.km > u) & (x.km <= v)
            if g.any(): Q.append(b | dict(method=m, bin=nm, n=int(g.sum()), cover=((y >= lo) & (y <= hi))[g].mean(), miss=(y > hi)[g].mean(), over=np.maximum(hi - y, 0)[g].mean(), severe=(y - hi > 5)[g].mean()))
    np.savez_compressed(f"{OUT}bounds_{p}_{e}.npz", y=y, idx=x.idx, **{f"{m}|{i}": X[m][i] for m in METHODS for i in range(3)}); return R, C, S, D, Z, V, Q


def constant(c, over, cert, miss=None):
    """constant margins at the same reserve, the same certified share, and the same miss rate. c: curve of one type, averaged over seeds"""
    f = c.sort_values("over"); O, E = f.over.to_numpy(), f.cert.to_numpy(); i = np.flatnonzero(E >= cert - 1e-12)
    need = O[-1] if not len(i) else O[0] if i[0] == 0 else O[i[0] - 1] + (cert - E[i[0] - 1]) / (E[i[0]] - E[i[0] - 1]) * (O[i[0]] - O[i[0] - 1]); d = dict(cert_same_reserve=np.interp(over, O, E), need=need, reached=bool(len(i)))
    if miss is not None: h = c.sort_values("miss"); d |= dict(reserve_same_miss=np.interp(miss, h.miss, h.over), miss_same_reserve=np.interp(over, O, f.miss))
    return d


if __name__ == "__main__":
    t0 = time.time()
    with ProcessPoolExecutor(7) as ex: A = list(ex.map(job, [(p, e) for p in sorted(ALL, key=lambda p: p != "Smart_ED") for e in range(3)]))
    T = {n: pd.DataFrame(sum((a[i] for a in A), [])) for i, n in enumerate(("summary", "curve", "schedules", "departure", "cold", "cars", "distance"))}
    for n, d in T.items(): d["type"] = pd.Categorical(d["type"], ALL); d.sort_values(["type", "seed"], kind="stable").to_csv(f"{OUT}{n}.csv", index=False)
    print("done", round(time.time() - t0), "s")

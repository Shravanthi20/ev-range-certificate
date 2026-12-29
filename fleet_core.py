"""Calibrators for records with overlapping trips, compiled with numba (PROTOCOL.md, Extensions XVI). One function runs one record; everything it uses before a trip comes from trips that had ended.
python fleet_core.py --inputs=L1   compares it with the earlier programs on saved records"""
import numpy as np, numba as nb
import certificate as K, earned as Q

W, M0, G, CAP = Q.W, float(Q.M0), .01, K.CAP
LEV = np.array([.01, .015, .02, .025, .03, .035, .04, .045, .05, .06, .07, .08, .10, .12, .15])
B = np.arange(1, 20) / 20; LOG = np.log(1 / K.DELTA)


def limits(n, tau=K.TAU):
    """lim[t]: most misses with which the certificate holds after trip t + 1; -1 if none"""
    lim = np.zeros(n + 2, np.int64); j = -1
    for t in range(n + 2):
        while K.log_evidence(np.array([j + 1]), t + 1, tau)[0] >= LOG: j += 1
        lim[t] = j
    return lim


def ended(start, end):
    """order of the ends, and for each trip the number of trips that had ended when it started"""
    o = np.argsort(end, kind="stable"); return o, np.searchsorted(end[o], start, side="right")


@nb.njit(cache=True)
def quant(src, tgt, n, level, top):
    """(level)-quantile of the mixture: src sorted, total weight 20; the n sorted target scores have weight 1. top: leave out the mass at +inf."""
    ns = len(src); w = M0 / ns; need = (level - 1e-12) * (M0 + n + (0. if top else 1.))
    if not top and need > M0 + n: return np.inf
    a, b = 0, n                                                                 # first target score whose cumulative weight reaches the level
    while a < b:
        c = (a + b) // 2
        if (c + 1) + w * np.searchsorted(src, tgt[c], side="right") >= need - 1e-9: b = c
        else: a = c + 1
    j = int(np.ceil((need - a) / w - 1e-6)); j = max(j, 1); v = src[j - 1] if j <= ns else np.inf
    if a < n: v = min(v, tgt[a])
    return v if v < np.inf else (max(src[-1], tgt[n - 1]) if n else src[-1])


@nb.njit(cache=True)
def run(y, mid_lo, mid_hi, st, sl, sh, order, k, grp, ngrp, car, lim, kind, par, count):
    """Bounds (lo, hi) and miss levels.
    kind 0: earned level, spare misses minus the trips under way if count; 1: constant level par[0]; 2: TCQR; 3: CQRmix; 4: par[0] for the first par[2] ended trips, then par[1]; 5: on/off, .08 if a spare miss is free; 6: earned level between par[0] and par[1] (kind 0 has .02 and .08).
    grp: distance group; ngrp = 1 uses no groups. car: number of the counter used by a trip (all 0 = one certificate per type)."""
    n = len(y); lo = np.zeros(n); hi = np.zeros(n); lev = np.zeros(n); ncar = car.max() + 1
    S = np.zeros((ncar, ngrp + 1), np.int64); T = np.zeros((ncar, ngrp + 1), np.int64); road = np.zeros((ncar, ngrp + 1), np.int64); eL = np.zeros(n); eH = np.zeros(n); tL = np.zeros(W + 1); tH = np.zeros(W + 1); m = 0; done = 0; aL = aH = .05
    if kind == 3: aL = aH = .10
    for i in range(n):
        eL[i] = (mid_lo[i] - y[i]) / st[i]; eH[i] = (y[i] - mid_hi[i]) / st[i]
        if kind == 3: eL[i] = eH[i] = max(eL[i], eH[i])
    for i in range(n):
        for q in range(done, k[i]):
            j = order[q]
            if m == W: drop(tL, m, eL[order[q - W]]); drop(tH, m, eH[order[q - W]]); m -= 1
            put(tL, m, eL[j]); put(tH, m, eH[j]); m += 1
            if kind == 3: aL = aL + G * (.10 - (0. if lo[j] <= y[j] <= hi[j] else 1.)); aH = aL
            else: aL += G * (.05 - (1. if y[j] < lo[j] else 0.)); aH += G * (.05 - (1. if y[j] > hi[j] else 0.))
            c = car[j]; road[c, 0] -= 1
            if ngrp > 1: road[c, 1 + grp[j]] -= 1
            if hi[j] < CAP:
                x = 1 if y[j] > hi[j] else 0; S[c, 0] += x; T[c, 0] += 1
                if ngrp > 1: S[c, 1 + grp[j]] += x; T[c, 1 + grp[j]] += 1
        done = max(done, k[i]); c = car[i]
        if kind in (2, 3):
            lo[i] = mid_lo[i] - st[i] * (np.inf if aL <= 0 else quant(sl, tL, m, 1 - aL, False)); hi[i] = mid_hi[i] + st[i] * (np.inf if aH <= 0 else quant(sh, tH, m, 1 - aH, False)); lev[i] = aH
        else:
            h = max(lim[T[c, 0]] - S[c, 0], -1) - (road[c, 0] if count else 0)
            if ngrp > 1: g = 1 + grp[i]; h = min(h, max(lim[T[c, g]] - S[c, g], -1) - (road[c, g] if count else 0))
            a = .02 + .06 * min(max(h, 0) / 4, 1.) if kind == 0 else par[0]
            if kind == 4 and k[i] >= par[2]: a = par[1]
            if kind == 5: a = .08 if h >= 1 else .02
            if kind == 6: a = par[0] + (par[1] - par[0]) * min(max(h, 0) / 4, 1.)
            hi[i] = mid_hi[i] + st[i] * quant(sh, tH, m, 1 - a, True); lev[i] = a; lo[i] = mid_lo[i] - st[i] * quant(sl, tL, m, .95, False)
        road[c, 0] += 1
        if ngrp > 1: road[c, 1 + grp[i]] += 1
        lo[i] = min(max(lo[i], -10.), 100.); hi[i] = min(max(hi[i], -10.), 100.)
    return lo, hi, lev


@nb.njit(cache=True)
def put(t, m, v):
    p = np.searchsorted(t[:m], v)
    for q in range(m, p, -1): t[q] = t[q - 1]
    t[p] = v


@nb.njit(cache=True)
def drop(t, m, v):
    p = np.searchsorted(t[:m], v)
    for q in range(p, m - 1): t[q] = t[q + 1]


@nb.njit(cache=True)
def follow(y, hi, order, k, lev, lim):
    """Certificate after every ended trip: certified share, first, lost certificates, share of certified states in which the reduced trips under way could cost the certificate, losses at a reduced trip"""
    n = len(y); S = T = 0; cert = np.zeros(n, np.bool_); first = 0; lost = lostred = 0; bare = 0; was = False; red = 0; nxt = 0; state = np.zeros(n, np.bool_)
    for q in range(n):
        j = order[q]
        while nxt < n and k[nxt] <= q: state[nxt] = lev[nxt] > .02 + 1e-12; red += state[nxt]; nxt += 1      # trips that left before this end
        red -= state[j]
        if hi[j] < CAP: S += y[j] > hi[j]; T += 1
        c = T > 0 and lim[T - 1] >= S; cert[q] = c
        if c and not first: first = q + 1
        if was and not c: lost += 1; lostred += state[j]
        if c and red > max(lim[T] - S, 0): bare += 1
        was = c
    return cert, first, lost, lostred, bare


METH = {"TCQR": (2, 0, 0), "CQRmix": (3, 0, 0), "Constant 0.02": (1, 0, 0), "Constant 0.02, scaled": (1, 1, 0), "Published": (0, 0, 0), "Simple": (0, 0, 1), "Published extension": (0, 1, 0), "Main": (0, 1, 1), "Main, per car": (0, 2, 1)}


class Rec:
    """one record of one type (or one bootstrap copy of it) with everything that does not depend on the method"""
    def __init__(s, r, idx=None, start=None, end=None, veh=None, y=None):
        n = len(r["y"]); idx = np.arange(n) if idx is None else idx; s.start = r["start"][idx] if start is None else start; s.end = r["end"][idx] if end is None else end; z = np.argsort(s.start, kind="stable"); idx = idx[z]; s.start, s.end = s.start[z], s.end[z]; s.idx = idx
        s.y = (r["y"] if y is None else y)[idx].astype(float); s.km = r["km"][idx]; v = r["veh"][idx] if veh is None else veh[z]; s.veh = np.unique(v, return_inverse=True)[1].astype(np.int64); s.grp = (r["plan"][idx] > 20).astype(np.int64); s.order, s.k = ended(s.start, s.end); s.k = np.minimum(s.k, np.arange(len(idx))); s.r = r
        s.o = {e: r[f"o_{e}"][idx] for e in range(3)}; a, b = r["src_lo"], r["src_hi"]; w = np.sqrt(2 + np.maximum(r["smed"], 0)); m = np.maximum(a, b); s.src = {0: (np.sort(a), np.sort(b)), 1: (np.sort(a / w), np.sort(b / w)), 3: (np.sort(m), np.sort(m))}

    def go(s, e, lim, kind, ext=0, count=1, par=(0., 0., 0.)):
        """ext 0: no scaling; 1: scaling and distance groups; 2: scaling and one certificate per car"""
        o = s.o[e]; n = len(s.y); st = np.sqrt(2 + np.maximum(o[:, 1], 0)) if ext else np.ones(n); a, b = s.src[3 if kind == 3 else min(ext, 1)]
        return run(s.y, o[:, 0], o[:, 2], st, a, b, s.order, s.k, s.grp, 2 if ext == 1 else 1, s.veh if ext == 2 else np.zeros(n, np.int64), lim, kind, np.array(par, float), bool(count))

    def method(s, e, lim, m):
        o = s.o[e]
        if m == "OQRNN": return np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100), np.full(len(o), .05)
        kind, ext, count = METH[m]; return s.go(e, lim, kind, ext, count, (.02, 0., 0.))


def load(p): return dict(np.load(f"results/fleet/{p}.npz"))


if __name__ == "__main__":
    import time, sys, os; from concurrent.futures import ProcessPoolExecutor
    t0 = time.time(); r = np.random.default_rng(0); bad = 0
    for _ in range(20000):
        src = np.sort(r.normal(0, 3, r.integers(30, 400)).round(r.integers(1, 6))); t = np.sort(r.normal(1, 3, r.integers(0, 201)).round(r.integers(1, 6))); l = r.choice(np.r_[1 - LEV, r.uniform(.85, .999)]); top = bool(r.integers(2)); bad += quant(src, np.r_[t, 0.], len(t), l, top) != Q.quantile(src, Q.M0, t, l, top)
    print("quantile, 20000 random cases, different:", bad)
    import drives_test as D, rwth_test as R
    for d, p, n in (("drives_test", "NMC02", 890), ("rwth_test", "iMiEV_iOn", 1200)):
        q = dict(np.load(f"results/{d}/{p}.npz")); q = {k: (v[:n] if v.ndim and k not in ("src_lo", "src_hi", "smed") else v) for k, v in q.items()}; q.setdefault("veh", q.get("car")); q.setdefault("plan", q["km"]); x = Rec(q); lim = limits(n); H = R.Spare(n); sq = lambda m: np.sqrt(2 + np.maximum(m, 0)); o = q["o_1"]
        A = {"TCQR": R.run(o, q["y"], q["src_lo"], q["src_hi"], x.order, x.k, H, "TCQR"), "CQRmix": R.run(o, q["y"], q["src_lo"], q["src_hi"], x.order, x.k, H, "CQRmix"), "Constant 0.02": R.run(o, q["y"], q["src_lo"], q["src_hi"], x.order, x.k, H, "Earned", fixed=.02, track=False), "Published": R.run(o, q["y"], q["src_lo"], q["src_hi"], x.order, x.k, H, "Earned", track=False), "Published extension": R.run(o, q["y"], q["src_lo"], q["src_hi"], x.order, x.k, H, "Earned", st=sq(o[:, 1]), ss=sq(q["smed"]), grp=x.grp, track=False)}
        for m, (lo, hi) in A.items(): z = x.method(1, lim, m); print(p, m, "largest difference", float(np.abs(z[0] - lo).max()), float(np.abs(z[1] - hi).max()))
        f = follow(x.y, A["Published"][1], x.order, x.k, x.method(1, lim, "Published")[2], lim); S = Q.stats(x.y[x.order], A["Published"][1][x.order]); print(p, "certified share", f[0].mean(), S["cert_share"], "first", f[1], S["first"])
    print(round(time.time() - t0), "s")

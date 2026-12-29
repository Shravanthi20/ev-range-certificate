"""Extensions VII: evidence-gated reserve margin ("earned margin"). Development on the six old platforms only.
The upper-tail level of the source-target mixture is set before each trip from the certificate's spare misses:
h_t = number of further misses the certificate at tau could absorb on this trip (-1 = it would not hold even without a miss).
python earned.py --dev"""
import sys, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import certificate as K, events
LOG = np.log(1 / K.DELTA)
M0, W = 20, 200


def spare_table(n, tau=K.TAU, jmax=12):
    """H[S,T] = largest j <= jmax with K_{T+1}(S+j) >= 1/delta, or -1. Exact for S <= T."""
    S = np.arange(n + jmax + 2)
    ok = np.stack([K.log_evidence(S, t + 1, tau) >= LOG for t in range(n + 1)], 1)     # K is decreasing in S
    lim = ok.sum(0) - 1                                                              # largest certified S at T+1
    return np.clip(lim[None, :] - np.arange(n + 1)[:, None], -1, jmax)


def quantile(src, m, tgt, level, open_top):
    """Weighted mixture quantile. open_top=False puts the test trip's mass at +inf (may give a full range);
    True leaves it out, so the largest score seen is the ceiling (validity then rests on the certificate alone)."""
    s = np.r_[src, tgt]; w = np.r_[np.full(len(src), m / len(src)), np.ones(len(tgt))]
    o = np.argsort(s); cw = np.cumsum(w[o]) / (w.sum() + (0 if open_top else 1))
    k = np.searchsorted(cw, level - 1e-12)
    return s[o][min(k, len(s) - 1)] if open_top or k < len(s) else np.inf


def earned(hi_b, y, src, H=None, a_min=0.02, a_max=0.08, need=2, fixed=None, guard=None, veh=None, open_top=True):
    """Upper bounds. fixed: constant level (baseline). guard: (c, on, off) CUSUM on recent misses -> cautious level."""
    n = len(y); hi = np.zeros(n); lev = np.zeros(n); S = T = 0; G = {}; state = {}; order, ended = events.events(y); y = np.asarray(y); e = y - hi_b; done = 0
    for i in range(n + 1):
        for j in order[done:ended[i] if i < n else n]:                                    # trips that have ended when trip i leaves
            if hi[j] < K.CAP:
                x = y[j] > hi[j]; T += 1; S += x
                if guard is not None:
                    c, on, off = guard; u = veh[j] if veh is not None else 0
                    G[u] = max(0.0, G.get(u, 0.0) + np.log1p(c * x) - np.log1p(c * K.TAU))
                    state[u] = G[u] >= on if not state.get(u, False) else G[u] > off
        if i == n: break
        done = ended[i]; v = veh[i] if veh is not None else 0
        a = fixed if fixed is not None else a_min + (a_max - a_min) * min(max(H[S, T], 0) / need, 1)
        if guard is not None and state.get(v, False): a = min(a, a_min)
        hi[i] = np.clip(hi_b[i] + quantile(src, M0, e[order[max(0, done - W):done]], 1 - a, open_top), -10, 100); lev[i] = a
    return hi, lev


def stats(y, hi, tau=K.TAU):
    S, T, cert, al = K.monitor(y, hi, tau); f = np.flatnonzero(cert)
    e = y - hi
    return dict(first=f[0] + 1 if len(f) else np.inf, cert_share=cert.mean(), held=cert[f[0]:].mean() if len(f) else np.nan,
                end=bool(cert[-1]), miss=(e > 0).mean(), over=np.maximum(-e, 0).mean(), over_med=np.median(np.maximum(-e, 0)),
                pin=np.maximum(.95 * e, -.05 * e).mean(), full=int((hi >= K.CAP).sum()), alarm=bool(al.any()),
                over20=np.maximum(-e[:20], 0).mean(), sev=(e > 5).mean())


def job(p):
    g = K.load("L1"); r = g["RAW"][p]; y = r["y"]; H = spare_table(len(y)); rows = []; V = r["veh"]
    ys = r["y_stress"]; t0 = int(r["stress_start"]); own = (V == str(r["stress_vehicle"])) & (np.arange(len(y)) >= t0)
    M = {f"fixed {a}": dict(fixed=a) for a in (.01, .02, .03, .04, .05, .06, .08)}
    M["fixed 0.05 closed"] = dict(fixed=.05, open_top=False)
    for a, b, c in itertools.product((.01, .02, .03), (.05, .08, .10), (1, 2, 4)): M[f"earned {a}/{b}/{c}"] = dict(H=H, a_min=a, a_max=b, need=c)
    for a, b, c in ((.02, .08, 2),):
        for nm, vv in (("stream", None), ("car", V)): M[f"earned {a}/{b}/{c} guard-{nm}"] = dict(H=H, a_min=a, a_max=b, need=c, guard=(1., 1.2, .3), veh=vv)
    for sd in g["SEEDS"]:
        o, os_ = r[f"o_{sd}"][:, 2], r[f"o_stress_{sd}"][:, 2]
        X = {m: (earned(o, y, r["src_hi"], **k)[0], earned(os_, ys, r["src_hi"], **k)[0]) for m, k in M.items()}
        cal = g["calib"]; oo, oz = r[f"o_{sd}"], r[f"o_stress_{sd}"]
        X["TCQR"] = tuple(cal(q[:, 0], q[:, 2], z, r["src_lo"], r["src_hi"])[1] for q, z in ((oo, y), (oz, ys)))
        X["A3 raw"] = (np.clip(o, -10, 100), np.clip(os_, -10, 100))
        for m, (h, hs) in X.items(): rows.append(dict(platform=p, seed=sd, method=m, **stats(y, h), miss_changed=(ys > hs)[own].mean()))
    return rows


if __name__ == "__main__":
    PL = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(sum(ex.map(job, PL), []))
    d.to_csv("results/earned_dev_L1.csv", index=False)
    a = d.groupby(["method", "platform"]).mean(numeric_only=True).groupby("method").mean()
    a["first"] = d.assign(f=d["first"].clip(upper=1e4)).groupby("method").f.median(); a["ncert"] = np.isfinite(d["first"]).groupby(d.method).sum()
    print(a.sort_values("cert_share", ascending=False).round(3).to_string())

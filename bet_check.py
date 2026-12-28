"""Extensions XIV and XIX (PROTOCOL.md): certificate with 19 fixed bets against adaptive (predictable) bets of Waudby-Smith and Ramdas and against
Wald's sequential test, in which one smaller risk has to be chosen in advance. The real records are those of the seven test types.
python bet_check.py   -> results/bet_check.csv"""
import sys; sys.argv = ["x", "--inputs=L1"]
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import certificate as K
L = np.log(1 / K.DELTA); TAU = K.TAU; B = np.arange(1, 20) / 20


def adaptive(x, c, tau=TAU):
    """log capital after every trip; x: records x trips, 0/1. The bet for a trip uses only the trips before it."""
    R, n = x.shape; s = np.full(R, .5); v = np.full(R, .25); cap = np.zeros(R); out = np.empty((R, n))
    for t in range(n):
        m, w = s / (t + 1), v / (t + 1); d = tau - m; lam = np.clip(d / (w + d * d), 0, c / (1 - tau))
        cap += np.log1p(lam * (tau - x[:, t])); out[:, t] = cap; s = s + x[:, t]; v = v + (x[:, t] - s / (t + 2)) ** 2
    return out


def grid(x, tau=TAU):
    S = np.cumsum(x, 1).astype(int); n = x.shape[1]; T = np.arange(1, n + 1)
    if len(x) == 1: z = S[0][:, None] * np.log1p(-B) - T[:, None] * np.log1p(-B * tau); return (z.max(1) + np.log(np.exp(z - z.max(1)[:, None]).mean(1)))[None]      # one long record
    H = np.stack([K.log_evidence(np.arange(n + 1), k, tau) for k in T], 1); return H[S, np.arange(n)]


def wald(x, p1, tau=TAU):
    """log likelihood ratio of a constant risk p1 to tau after every trip. It equals the evidence of the article with the single bet b = (tau - p1) / (tau (1 - p1))."""
    S = np.cumsum(x, 1); T = np.arange(1, x.shape[1] + 1); r = S * np.log(p1 / tau) + (T - S) * np.log((1 - p1) / (1 - tau)); b = (tau - p1) / (tau * (1 - p1)); assert np.allclose(r, S * np.log1p(-b) - T * np.log1p(-b * tau)); return r


METHODS = {"grid": grid, "adaptive 1/2": lambda x: adaptive(x, .5), "adaptive 3/4": lambda x: adaptive(x, .75), "Wald 0.02": lambda x: wald(x, .02), "Wald 0.05": lambda x: wald(x, .05)}


def job(a):
    kind, p, seed, R = a; rng = np.random.default_rng(seed); O = []
    if kind == "time": x = (rng.random((R, 1000)) < p).astype(float); bad = None
    else: x, bad, _ = K.streams(kind, TAU, 861, R, rng); x = x.astype(float)
    for m, f in METHODS.items():
        c = f(x) >= L
        if bad is None: g = np.where(c.any(1), c.argmax(1) + 1, np.inf); O.append(dict(part="time", case=p, method=m, median=np.quantile(g, .5, method="higher"), share=np.isfinite(g).mean()))
        else: O.append(dict(part="wrong", case=kind, method=m, share=(c & bad).any(1).mean()))
    return O


def real():
    O = []
    def add(p, s, y, hi):                                    # trips with a full-range bound are not counted, as in certificate.monitor
        k = np.flatnonzero(hi < K.CAP); pos = np.searchsorted(k, np.arange(len(y)), side="right") - 1
        for m, f in METHODS.items():
            c = f((y > hi)[k][None].astype(float))[0] >= L; O.append(dict(part="real", case=p, seed=s, method=m, median=k[c.argmax()] + 1 if c.any() else np.inf, share=np.where(pos >= 0, c[np.maximum(pos, 0)], False).mean()))
    import fleet_core as F
    w = pd.read_csv("results/fleet/summary.csv").query("method == 'Constant 0.02, scaled'").set_index(["type", "seed"])
    for p in ("VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3", "Audi_e-tron", "Smart_ED", "iMiEV_iOn"):
        z = F.Rec(F.load(p)); lim = F.limits(len(z.y))
        for s in range(3): hi = z.method(s, lim, "Constant 0.02, scaled")[1]; add(p, s, z.y[z.order], hi[z.order])
    g = pd.DataFrame([o for o in O if o["method"] == "grid"]).set_index(["case", "seed"]); w = w.loc[g.index]
    assert (g["median"] == w["first"]).all() and np.allclose(g.share, w.cert), "the grid must reproduce the published certificates"; print("published certificates reproduced in", len(g), "runs")
    return O


if __name__ == "__main__":
    J = [("time", p, 200 + i, 4000) for i, p in enumerate((0, .02, .04, .05, .07))] + [(k, None, 300 + i, 20000) for i, k in enumerate(("constant", "drifting", "bursty"))]
    with ProcessPoolExecutor(5) as X: S = X.map(job, J); R = real(); R = sum(S, []) + R
    R = pd.DataFrame(R); R.to_csv("results/bet_check.csv", index=False)
    print(R[R.part == "time"].pivot(index="method", columns="case", values=["median", "share"]).round(3).to_string()); print(R[R.part == "wrong"].pivot(index="method", columns="case", values="share").round(4).to_string())
    q = R[R.part == "real"]; print(q.groupby(["case", "method"], sort=False)["median"].apply(lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v)).unstack().to_string()); print(q.groupby(["case", "method"], sort=False).share.mean().unstack().round(3).to_string())

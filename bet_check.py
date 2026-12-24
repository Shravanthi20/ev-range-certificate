"""Extensions XIV (PROTOCOL.md): certificate with fixed bets against adaptive (predictable) bets of Waudby-Smith and Ramdas.
python bet_check.py   -> results/bet_check.csv"""
import sys; sys.argv = ["x", "--inputs=L1"]
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import certificate as K
L = np.log(1 / K.DELTA); TAU = K.TAU


def adaptive(x, c, tau=TAU):
    """log capital after every trip; x: records x trips, 0/1. The bet for a trip uses only the trips before it."""
    R, n = x.shape; s = np.full(R, .5); v = np.full(R, .25); cap = np.zeros(R); out = np.empty((R, n))
    for t in range(n):
        m, w = s / (t + 1), v / (t + 1); d = tau - m; lam = np.clip(d / (w + d * d), 0, c / (1 - tau))
        cap += np.log1p(lam * (tau - x[:, t])); out[:, t] = cap; s = s + x[:, t]; v = v + (x[:, t] - s / (t + 2)) ** 2
    return out


def grid(x, tau=TAU):
    S = np.cumsum(x, 1).astype(int); n = x.shape[1]; T = np.arange(1, n + 1); H = np.stack([K.log_evidence(np.arange(n + 1), k, tau) for k in T], 1); return H[S, np.arange(n)]


METHODS = {"grid": grid, "adaptive 1/2": lambda x: adaptive(x, .5), "adaptive 3/4": lambda x: adaptive(x, .75)}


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
    import review3_eval as V, earned as Q, drives_test as D
    for p in ("VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3"):
        r = np.load(f"results/clean/clean/{p}.npz"); y = r["y"]
        for s in range(3): add(p, s, y, Q.earned(r[f"o_{s}"][:, 2], y, r["src_hi"], fixed=.02)[0])
    for p in D.TYPES:
        r = dict(np.load(f"results/drives_test/{p}.npz")); y = r["y"]; order, k = D.ended(pd.DataFrame(dict(start=r["start"], end=r["end"]))); H = Q.spare_table(len(y))
        for s in range(3): add(p, s, y[order], D.run(r[f"o_{s}"], y, r["src_lo"], r["src_hi"], order, k, H, "Constant", fixed=.02)[1][order])
    a = pd.read_csv("results/clean/methods.csv").query("kind == 'clean' and L == -10 and method == 'Constant 0.02'").rename(columns=dict(platform="type")); b = pd.read_csv("results/drives_test/summary.csv").query("method == 'Constant 0.02'")
    w = pd.concat([a, b]).set_index(["type", "seed"]); g = pd.DataFrame([o for o in O if o["method"] == "grid"]).set_index(["case", "seed"]); w = w.loc[g.index]
    assert (g["median"] == w["first"]).all() and np.allclose(g.share, w.cert), "the grid must reproduce the published certificates"; print("published certificates reproduced in", len(g), "runs")
    return O


if __name__ == "__main__":
    J = [("time", p, 200 + i, 4000) for i, p in enumerate((0, .02, .04, .05, .07))] + [(k, None, 300 + i, 20000) for i, k in enumerate(("constant", "drifting", "bursty"))]
    with ProcessPoolExecutor(5) as X: S = X.map(job, J); R = real(); R = sum(S, []) + R
    R = pd.DataFrame(R); R.to_csv("results/bet_check.csv", index=False)
    print(R[R.part == "time"].pivot(index="method", columns="case", values=["median", "share"]).round(3).to_string()); print(R[R.part == "wrong"].pivot(index="method", columns="case", values="share").round(4).to_string())
    q = R[R.part == "real"]; print(q.groupby(["case", "method"], sort=False)["median"].apply(lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v)).unstack().to_string()); print(q.groupby(["case", "method"], sort=False).share.mean().unstack().round(3).to_string())

"""Extensions XI, S2, S3, S5, S6 from the forecasts of clean_run.py. python review3_eval.py"""
import sys; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, certificate as K, earned as Q, longfix as LF, events
from earned_eval import SET
from concurrent.futures import ProcessPoolExecutor
DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]; TEST = ["VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3"]
LEV = [.01, .015, .02, .025, .03, .035, .04, .045, .05, .06, .07, .08, .10, .12, .15]; OUT = "results/clean/"; sq = lambda m: np.sqrt(2 + np.maximum(m, 0))
BINS = {"0.5-5": (0, 5), "5-10": (5, 10), "10-20": (10, 20), "20-50": (20, 50), ">50": (50, 1e9), ">20": (20, 1e9)}


def load(L):
    """calib and pid with lower limit L"""
    o = open; import builtins
    def op(f, *a, **k):
        h = o(f, *a, **k)
        if f in ("posthoc.py", "revision.py"):
            import io; s = h.read(); assert "-10, 100" in s; return io.StringIO(s.replace("-10, 100", f"{L}, 100").replace("neginf=-10", f"neginf={L}"))
        return h
    builtins.open = op
    try: return K.load("L1")
    finally: builtins.open = o


def bounds(r, s, g, H, L):
    o, y, a, b = r[f"o_{s}"], r["y"], r["src_lo"], r["src_hi"]; c = lambda **k: g["calib"](o[:, 0], o[:, 2], y, a, b, **k); T = c(); C = lambda x: np.clip(x, L, 100); st = sq(o[:, 1]); ss = sq(r["smed"])
    M = {"OQRNN": (C(o[:, 0]), C(o[:, 2])), "TCQR": T, "CQRmix": c(sym=True), "PID": g["pid"](r, s, y, .1, False), "Constant 0.02": (T[0], Q.earned(o[:, 2], y, b, fixed=.02)[0]),
         "Earned": (T[0], Q.earned(o[:, 2], y, b, H, **SET)[0]), "Extension": (LF.lower(o, y, a, ss, st), LF.upper(o, y, b, ss, st, H, (r["plan"] > 20).astype(int)))}
    return M


def job(a):
    kind, L, p = a; r = dict(np.load(f"{OUT}{kind}/{p}.npz")); g = load(L)
    if "end" in r: r["y"] = events.Stream(r["y"], *events.arrivals(r["start"], r["end"]))      # development types (Extensions XXIV)
    y, km = r["y"], r["km"]; H = Q.spare_table(len(y)); R, C, D, W = [], [], [], []
    for s in range(3):
        M = bounds(r, s, g, H, L); b0 = dict(kind=kind, L=L, platform=p, seed=s)
        for m, (lo, hi) in M.items():
            q = Q.stats(y, hi); cov = (y >= lo) & (y <= hi); w = hi - lo
            R.append(b0 | dict(method=m, first=q["first"], cert=q["cert_share"], cover=cov.mean(), first20=cov[:20].mean(), miss=q["miss"], lower_miss=(y < lo).mean(), over=q["over"], width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * np.maximum(y - hi, 0)).mean(), min_hi=hi.min()))
            if L == -10:
                k = r["plan"] > 20; z = Q.stats(np.asarray(y)[k], hi[k]) if k.sum() else dict(first=np.nan, cert_share=np.nan); R[-1] |= dict(n_long=k.sum(), long_first=z["first"], long_cert=z["cert_share"])
                if p in TEST: D.append((p, s, m, np.c_[cov, y > hi, np.maximum(hi - y, 0)]))
        if L == -10:
            for l in LEV: q = Q.stats(y, Q.earned(r[f"o_{s}"][:, 2], y, r["src_hi"], fixed=l)[0]); C.append(b0 | dict(level=l, over=q["over"], cert=q["cert_share"], miss=q["miss"]))
    if D:                                    # week-bootstrap interval per distance bin
        S = {m: np.mean([x[3] for x in D if x[2] == m], 0) for m in M}; wk = pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy(); u, inv = np.unique(wk, return_inverse=True); I = [np.flatnonzero(inv == i) for i in range(len(u))]; rng = np.random.default_rng(0); P = [np.concatenate([I[i] for i in rng.integers(0, len(u), len(u))]) for _ in range(2000)]
        for bn, (x0, x1) in BINS.items():
            k = (km > x0) & (km <= x1)
            for m in M:
                B = np.array([S[m][i][k[i]].mean(0) if k[i].any() else [np.nan] * 3 for i in P]); e = S[m][k].mean(0) if k.any() else [np.nan] * 3
                W.append(dict(kind=kind, platform=p, method=m, bin=bn, n=int(k.sum())) | {f"{v}{q}": z for j, v in enumerate(("cover", "miss", "over")) for q, z in (("", e[j]), ("_lo", np.nanpercentile(B[:, j], 2.5)), ("_hi", np.nanpercentile(B[:, j], 97.5)))})
    return R, C, W


if __name__ == "__main__":
    J = [(k, L, p) for k in ("raw", "clean") for L in (-10, -100) for p in TEST + DEV]
    with ProcessPoolExecutor(8) as ex: X = list(ex.map(job, J))
    R, C, W = (pd.DataFrame(sum((x[i] for x in X), [])) for i in range(3)); R.to_csv(OUT + "methods.csv", index=False); C.to_csv(OUT + "curve.csv", index=False); W.to_csv(OUT + "distance_ci.csv", index=False)
    R["g"] = R.platform.where(R.platform.isin(TEST), "Dev"); num = ["cover", "first20", "miss", "over", "cert", "width", "winkler"]; a = R.groupby(["g", "method", "kind", "L", "platform"])[num].mean().groupby(["g", "method", "kind", "L"]).mean()
    print("RAW -> CLEAN at -10"); z = a.xs(-10, level="L").unstack("kind"); print(z[["cover", "miss", "over", "cert", "winkler"]].round(3).to_string()); print("smallest upper bound", R.min_hi.min().round(2))
    q = a.unstack("L"); print("RANGE largest |change| -10 -> -100:", {v: round(float((q[v][-100] - q[v][-10]).abs().max()), 4) for v in num}); d = (q.xs(-100, axis=1, level=1) - q.xs(-10, axis=1, level=1)); print(d[(d.abs() > 5e-4).any(axis=1)].round(4).to_string())
    f = lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v); print("first", R[R.L == -10].groupby(["platform", "kind", "method"])["first"].apply(f).unstack("kind").loc[lambda x: x.index.get_level_values(1).isin(["OQRNN", "Earned", "TCQR"])].to_string())
    k = R[(R.L == -10) & (R.kind == "clean")]; print("CERTIFICATE ON TRIPS > 20 km (planned)"); print(k.groupby(["platform", "method"]).agg(n=("n_long", "first"), first=("long_first", f), cert=("long_cert", "mean")).loc[TEST].round(2).to_string())

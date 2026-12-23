"""EXPLORATORY feasibility check. Anytime-valid certificate (betting e-process, mixture over bets) that the reserve-violation
rate is below tau with 95 % confidence: first trip at which it is issued. Null: each trip's conditional miss prob >= tau."""
import sys
from concurrent.futures import ProcessPoolExecutor
def job(p):
    sys.argv = ["x", "--inputs=L1"]; g = {}
    exec(open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0], g)
    np, calib = g["np"], g["calib"]; r = g["RAW"][p]; y = r["y"]; out = []
    for sd in g["SEEDS"]:
        o = r[f"o_{sd}"]
        for m, hi in (("A3", np.clip(o[:, 2], -10, 100)), ("TCQR", calib(o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])[1])):
            x = (y > hi).astype(float)
            for tau in (.10, .15, .20):
                lam = np.linspace(.05, .95, 19)[:, None] / (1 - tau)
                W = np.exp(np.cumsum(np.log1p(lam * (tau - x)), 1)).mean(0)
                h = np.where(W >= 20)[0]
                out.append((p, len(y), sd, m, tau, x.mean(), h[0] + 1 if len(h) else np.inf))
    return out
if __name__ == "__main__":
    import numpy as np, pandas as pd
    rng = np.random.default_rng(0)                                   # validity: true miss rate exactly tau
    for tau in (.10, .15, .20):
        x = (rng.random((4000, 861)) < tau).astype(float); lam = np.linspace(.05, .95, 19) / (1 - tau)
        W = np.mean([np.exp(np.cumsum(np.log1p(l * (tau - x)), 1)) for l in lam], 0)
        print(f"false certificates at tau={tau}: {(W.max(1) >= 20).mean():.3f} (must be <= 0.05)")
    PL = ["BMW_i3", "Leaf_EV", "PHEV_1.4L", "PHEV_1.5L", "PHEV_1.8L", "PHEV_2.0L"]
    with ProcessPoolExecutor(3) as ex:
        D = pd.DataFrame(sum(ex.map(job, PL), []), columns="platform trips seed method tau miss first".split())
    D.to_csv("results/certificate_check_L1.csv", index=False)
    print(D.groupby(["platform", "trips", "method", "tau"])["first"].median().unstack("tau").to_string())

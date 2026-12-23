"""E32: closed-loop validity of the earned margin. Scores are simulated, so the true miss probability p_t of every trip is known."""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import t as st
import certificate as K, earned as Q, earned_eval as V
N, DF = 500, 4
SC = {"no shift": lambda n: (np.zeros(n), np.ones(n)), "target 2x noisier": lambda n: (np.zeros(n), np.full(n, 2.)),
      "target biased": lambda n: (np.full(n, 2.), np.ones(n)), "change at trip 200": lambda n: (np.where(np.arange(n) < 200, 0, 1.5), np.where(np.arange(n) < 200, 1, 1.5)),
      "drift": lambda n: (np.linspace(0, 3, n), np.linspace(1, 2, n))}
H = None


def job(a):
    global H
    k, seed, R = a; H = Q.spare_table(N) if H is None else H; r = np.random.default_rng(seed); mu, sd = SC[k](N); out = []
    for _ in range(R):
        src = r.standard_t(DF, 300); y = mu + sd * r.standard_t(DF, N) + 40
        for m, kw in (("earned", dict(H=H, **V.SET)), ("fixed 0.02", dict(fixed=.02))):
            hi, _ = Q.earned(np.full(N, 40.), y, src, **kw); p = st.sf((hi - 40 - mu) / sd, DF); S, T, c, al = K.monitor(y, hi)
            pb = np.cumsum(p) / np.arange(1, N + 1)
            out.append(dict(scenario=k, method=m, false_cert=bool((c & (pb >= K.TAU)).any()), false_alarm=bool((al & (pb <= K.TAU)).any()), first=c.argmax() + 1 if c.any() else np.inf, share=c.mean(), risk=p.mean(), margin=(hi - 40).mean()))
    return out


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: d = pd.DataFrame(sum(ex.map(job, [(k, 100 * i + j, 200) for i, k in enumerate(SC) for j in range(5)]), []))
    g = d.groupby(["scenario", "method"]); a = g[["false_cert", "false_alarm", "share", "risk", "margin"]].mean(); a["median_first"] = g["first"].median()
    a.to_csv("results/earned_sim.csv"); print(a.round(4).to_string())

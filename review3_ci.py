"""Extensions XI, S2: week-bootstrap intervals of the main differences on the corrected data."""
import sys; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, earned as Q, review3_eval as V
from concurrent.futures import ProcessPoolExecutor
def job(p):
    r = dict(np.load(f"results/clean/clean/{p}.npz")); g = V.load(-10); y, km = r["y"], r["km"]; H = Q.spare_table(len(y)); S = {}
    for s in range(3):
        for m, (lo, hi) in V.bounds(r, s, g, H, -10).items(): S[m] = S.get(m, 0) + np.c_[(y >= lo) & (y <= hi), y > hi, np.maximum(hi - y, 0)] / 3
    wk = pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy(); u, inv = np.unique(wk, return_inverse=True); I = [np.flatnonzero(inv == i) for i in range(len(u))]; rng = np.random.default_rng(0); P = [np.concatenate([I[i] for i in rng.integers(0, len(u), len(u))]) for _ in range(2000)]; O = []
    for a, b, k in (("Earned", "OQRNN", km > 0), ("Earned", "CQRmix", km > 0), ("Earned", "TCQR", km > 0), ("Earned", "Constant 0.02", km > 0), ("Extension", "Earned", km > 20)):
        D = S[a] - S[b]; B = np.array([D[i][k[i]].mean(0) if k[i].any() else [np.nan] * 3 for i in P])
        for j, v in enumerate(("cover", "miss", "over")): O.append(dict(platform=p, a=a, b=b, long=not k.all(), v=v, d=D[k][:, j].mean(), lo=np.nanpercentile(B[:, j], 2.5), hi=np.nanpercentile(B[:, j], 97.5)))
    return O
if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex: d = pd.DataFrame(sum(ex.map(job, V.TEST), []))
    d.to_csv("results/clean/ci.csv", index=False); print(d.round(3).to_string())

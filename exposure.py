"""How often the rule h >= 1 left the certificate unprotected when drives overlap (reviews, December 2026). Reads saved results only. python exposure.py --inputs=L1 -> results/exposure.csv"""
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import earned as Q, rwth_test as R


def job(a):
    d, p, s = a; r = dict(np.load(f"results/{d}/{p}.npz")); o, y = r[f"o_{s}"], r["y"]; n = len(y); order, k = R.ended(r["start"], r["end"]); H = R.Spare(n + 1)
    hi = R.run(o, y, r["src_lo"], r["src_hi"], order, k, H, "Earned", low=False)[1]; red = np.zeros(n, bool); m = np.arange(n) - k; S = T = done = 0; free = lambda: H.lim[T] - S
    for i in range(n):
        for j in order[done:k[i]]: S += int(y[j] > hi[j]); T += 1
        done = max(done, k[i]); red[i] = free() >= 1
    S = T = 0; cert, bare = [], []; pos = np.empty(n, int); pos[order] = np.arange(n)
    for q, j in enumerate(order):
        S += int(y[j] > hi[j]); T += 1; c = H.lim[T - 1] >= S; cert.append(c); bare.append(c and int((red & (r["start"] <= r["end"][j]) & (pos > q)).sum()) > max(free(), 0))
    cert = np.array(cert); lost = np.flatnonzero(cert[:-1] & ~cert[1:]) + 1
    return dict(type=p, seed=s, trips=n, m_median=np.median(m), m_mean=m.mean(), m_max=m.max(), alone=(m == 0).mean(), reduced=red.mean(), exposed_share=np.sum(bare) / cert.sum(), losses=len(lost), lost_on_reduced=int(red[order[lost]].sum()))


if __name__ == "__main__":
    with ProcessPoolExecutor(7) as X: B = pd.DataFrame(X.map(job, [("drives_test", p, s) for p in ("LFP01", "NMC01", "NMC02", "NMC03") for s in range(3)] + [("rwth_test", p, s) for p in ("iMiEV_iOn", "Smart_ED") for s in range(3)]))
    B.to_csv("results/exposure.csv", index=False); pd.set_option("display.width", 200); print(B.groupby("type").mean(numeric_only=True).drop(columns="seed").round(3).to_string())

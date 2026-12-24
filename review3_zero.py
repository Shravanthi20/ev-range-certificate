"""Extensions XI: Tesla results without the trips that end at a displayed SOC of 0 %. python review3_zero.py --inputs=L1"""
import numpy as np, tesla_test as TS, review3_eval as V, earned as Q
t = TS.tesla(); z = ((t.soc_start - t.dsoc) <= 0).to_numpy(); print("trips ending at 0 %:", z.sum(), "of", len(z))
for kind in ("raw", "clean"):
    r = dict(np.load(f"results/clean/{kind}/Tesla_Model_3.npz")); g = V.load(-10); y = r["y"]; H = Q.spare_table(len(y)); A = {}
    assert np.allclose(y, t.dsoc)
    for s in range(3):
        for m, (lo, hi) in V.bounds(r, s, g, H, -10).items():
            for n, k in (("all", z | True), ("without", ~z)): q = Q.stats(y[k], hi[k]); A.setdefault((m, n), []).append([((y >= lo) & (y <= hi))[k].mean(), q["miss"], q["over"], q["cert_share"]])
    for k, v in A.items(): print(kind, *k, np.mean(v, 0).round(3))

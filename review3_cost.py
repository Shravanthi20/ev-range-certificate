"""Extensions XI, S4. python review3_cost.py --inputs=L1 <threads> <OQRNN|TCQR|Earned|Final>: one fresh process per row, so that peak memory belongs to one method.
Earned is the first version of the rule (no scaling). Final is the rule of the article: scaling, distance groups, spare misses minus the trips under way, severity certificate. Its bounds are compared with fleet_core.py in final_cost.py."""
import sys, time, os
n_thr, METH = int(sys.argv[2]), sys.argv[3]; os.environ["OMP_NUM_THREADS"] = str(n_thr)
import numpy as np, psutil, copy, torch
torch.set_num_threads(n_thr); base = psutil.Process().memory_info().rss
import certificate as K, earned as Q
g = K.load("L1") if METH == "TCQR" else None
import final_test as F, zoe_test as Z
from sklearn.model_selection import GroupKFold
E = F.E; cfg = Z.CFG; X = F.new_trips(); X = X[X.platform == "VW_ID3"].sort_values("start_time").reset_index(drop=True); pc = time.perf_counter; before = psutil.Process().memory_info().rss
t = pc(); net, sc, med, _ = E._b3_train(E.T, 0, *cfg[0]); train = pc() - t; t = pc()
if METH != "OQRNN":
    for tr, va in GroupKFold(5).split(E.T, groups=E.T.block): F.quant(*E._b3_train(E.T.iloc[tr], 0, *cfg[0])[:3], E.T.iloc[va])
folds = pc() - t; f = np.load("results/final_test/VW_ID3.npz"); y, o, sl, sh = f["y"], f["o_0"], f["src_lo"], f["src_hi"]; x = torch.tensor(sc.transform(X[E.FE].fillna(med)), dtype=torch.float32); ye = torch.tensor(X.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(net.body[2].parameters(), lr=cfg[1][0]); T = {k: [] for k in ("forecast", "bounds", "update")}; H = Q.spare_table(len(y)) if METH == "Earned" else None; S = 0
def wq(src, tgt, lev): return Q.quantile(src, 20, tgt, lev, False)
if METH == "Final":
    from final_cost import Final; R = Final(np.load("results/fleet/VW_ID3.npz"))
    for i in range(300): R.end(i); R.bound(i)
    R.end(300)
for i in range(300, 1000):
    a = pc()
    with torch.no_grad(): net(x[i:i+1])
    b = pc()
    if METH == "TCQR": wq(sl, (o[:, 0] - y)[i-200:i], .95); wq(sh, (y - o[:, 2])[i-200:i], .95)
    if METH == "Earned": lev = .02 + .06 * min(max(H[min(S, 20), i], 0) / 4, 1); wq(sl, (o[:, 0] - y)[i-200:i], .95); Q.quantile(sh, 20, (y - o[:, 2])[i-200:i], 1 - lev, True)
    if METH == "Final": R.bound(i)
    c = pc()
    for _ in range(cfg[1][1]): opt.zero_grad(); E.pinball(net(x[i:i+1]), ye[i:i+1]).backward(); opt.step()
    if METH == "Earned": K.log_evidence(np.arange(3, 11), i, .1) >= Q.LOG
    if METH == "Final": R.end(i + 1)
    d = pc()
    for k, v in zip(T, (b - a, c - b, d - c)): T[k].append(1e3 * v)
par = sum(p.numel() for p in net.parameters()); m = psutil.Process().memory_info(); st = 0 if METH == "OQRNN" else 2 * len(sl) + 400
print(f"{METH} threads {n_thr}: train {train:.1f} s, out-of-fold {folds:.1f} s | " + ", ".join(f"{k} {np.median(v):.2f} (p99 {np.percentile(v, 99):.2f})" for k, v in T.items()) + f" ms | total {sum(np.median(v) for v in T.values()):.2f} | parameters {par}, scores {st}, kB {4 * (par + st) / 1000:.1f} | peak {m.peak_wset / 1e6:.0f} MB, before training {before / 1e6:.0f}, python+torch {base / 1e6:.0f}")

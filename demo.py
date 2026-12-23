"""The trust certificate and the earned reserve margin on simulated trips. Needs no dataset; runs in seconds. python demo.py"""
import numpy as np
import certificate as K, earned as Q
from earned_eval import SET                      # the fixed settings of the paper

rng = np.random.default_rng(0); n = 300
upper = rng.uniform(3, 15, n)                    # forecaster's upper quantile of the SOC drop (pp)
used = upper + rng.normal(-2.0, 1.5, n)          # SOC drop that then happened (pp)
source = rng.normal(-1.5, 1.5, 1000)             # out-of-fold scores (used - upper) from the training vehicles

bound, level = Q.earned(upper, used, source, Q.spare_table(n), **SET)
S, T, certified, alarm = K.monitor(used, bound)
U = K.upper_bound(S, T)
print("trip  misses  proven upper limit on average risk  certified  tail level")
for t in (10, 30, 45, 60, 100, 200, 300):
    print(f"{t:4d}  {S[t-1]:6d}  {100*U[t-1]:33.1f}%  {str(bool(certified[t-1])):>9}  {level[t-1]:.3f}")
print("first certified trip:", int(certified.argmax()) + 1 if certified.any() else "none")

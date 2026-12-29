"""PROTOCOL.md, Extensions XXIII, point 2: simulated fleets in which missed trips last longer. The risk at each departure is exactly the limit of 10 %.
python departure_sim.py   ->  results/margin/departure_sim.csv"""
import heapq
import numpy as np, pandas as pd
import fleet_core as F


def record(g, n=600, cars=30, p=.10, slow=3., lim=None):
    """events in the order of time; ever certified: ordinary certificate (finished trips) and certificate at departure (open trips count as misses); mean number of other trips under way at a departure"""
    gap = g.exponential(1., n); start = np.cumsum(gap); miss = g.random(n) < p; end = start + g.exponential(cars / 3, n) * np.where(miss, slow, 1.); S = T = m = w = 0; a = b = False; Q = []
    for i in range(n):
        while Q and Q[0][0] <= start[i]:
            j = heapq.heappop(Q)[1]; S += miss[j]; T += 1; m -= 1; a |= lim[T - 1] >= S; b |= lim[T + m - 1] >= S + m
        w += m; heapq.heappush(Q, (end[i], i)); m += 1; b |= lim[T + m - 1] >= S + m
    return a, b, w / n


if __name__ == "__main__":
    N = 4000; lim = F.limits(700); g = np.random.default_rng(23); r = np.array([record(g, lim=lim) for _ in range(N)]).mean(0); q = pd.DataFrame([dict(records=N, trips=600, risk_at_departure=.10, slower=3., ordinary=r[0], departure=r[1], under_way=r[2])]); q.to_csv("results/margin/departure_sim.csv", index=False); print(q.to_string())

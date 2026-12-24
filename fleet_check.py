"""Independent check of Extensions XVI, F1 and F3, written from the formulas of the article only: no module of this project is imported.
python fleet_check.py [types]   compares the main method, the simple margin and the severity certificate with results/fleet/summary.csv
python fleet_check.py <fleets> results/audi_fleets fleet   the same for the fleets of Extensions XVII"""
import sys, bisect, math, time
from fractions import Fraction
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
DIR, KEY = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("results/fleet", "type")
BETS = [i / 20 for i in range(1, 20)]; TAU, DELTA = .10, .05


def evidence(S, T, tau=TAU):
    """K_T(tau) for S misses in T trips"""
    return sum(math.exp(S * math.log(1 - b) - T * math.log(1 - b * tau)) for b in BETS) / len(BETS)


def spare(S, T, memo={}):
    """h: the most further misses with which the certificate would hold on the next trip; -1 if none"""
    if (S, T) not in memo:
        j = -1
        while evidence(S + j + 1, T + 1) >= 1 / DELTA: j += 1
        memo[S, T] = j
    return memo[S, T]


def upper_quantile(old, new, level):
    """smallest score at which the training scores (total weight 20) and the recent scores (weight 1 each) reach the level; no mass at infinity"""
    s = np.concatenate([old, new]); w = np.concatenate([np.full(len(old), 20 / len(old)), np.ones(len(new))]); o = np.argsort(s, kind="stable"); c = np.cumsum(w[o]); return s[o][np.argmax(c >= (level - 1e-12) * c[-1])]


def job(a):
    p, e, scaled = a; r = np.load(f"{DIR}/{p}.npz"); y, f, start, end = r["y"], r[f"o_{e}"], r["start"], r["end"]; n = len(y); far = r["plan"] > 20; w = lambda med: np.sqrt(2 + np.maximum(med, 0)) if scaled else np.ones(len(med)); wt = w(f[:, 1]); old = r["src_hi"] / w(r["smed"]); beta = np.zeros(n); reduced = np.zeros(n, bool); by_end = sorted(range(n), key=lambda i: (end[i], i)); ends = [end[i] for i in by_end]
    for i in range(n):
        past = by_end[:bisect.bisect_right(ends, start[i])]; road = np.flatnonzero(end[:i] > start[i]).tolist(); assert len(past) + len(road) == i
        def free(member): c = [j for j in past if member(j) and beta[j] < 100]; return spare(int(sum(y[j] > beta[j] for j in c)), len(c)) - sum(member(j) for j in road)
        h = free(lambda j: True)
        if scaled: h = min(h, free(lambda j: far[j] == far[i]))
        a_ = .02 + .06 * min(max(h, 0) / 4, 1); reduced[i] = a_ > .02; recent = np.array(past[-200:], int); beta[i] = min(100, f[i, 2] + wt[i] * upper_quantile(old, (y[recent] - f[recent, 2]) / wt[recent], 1 - a_))
    S = T = 0; cert = []; sev = []; lost_red = 0; G = [0.] * len(BETS)
    for i in by_end:
        if beta[i] < 100: S += int(y[i] > beta[i]); T += 1; l = min(max(y[i] - beta[i], 0) / 10, 1); G = [g + math.log(1 - b * l) - math.log(1 - b * .05) for g, b in zip(G, BETS)]
        now = T > 0 and evidence(S, T) >= 1 / DELTA; lost_red += bool(cert and cert[-1] and not now and reduced[i]); cert.append(now); sev.append(sum(math.exp(g) for g in G) / len(G) >= 1 / DELTA)
    return dict(type=p, seed=e, method="Main" if scaled else "Simple", cert=np.mean(cert), first=cert.index(True) + 1, miss=np.mean(y > beta), over=np.mean(np.maximum(beta - y, 0)), severe=np.mean(y - beta > 5), sev_cert=np.mean(sev), lost=sum(a and not b for a, b in zip(cert, cert[1:])), lost_reduced=lost_red)


if __name__ == "__main__":
    t0 = time.time(); P = sys.argv[1].split(",") if len(sys.argv) > 1 else ["VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3", "Audi_e-tron", "Smart_ED", "iMiEV_iOn"]
    with ProcessPoolExecutor(4) as ex: A = pd.DataFrame(ex.map(job, [(p, e, m) for p in P for m in (True, False) for e in range(3)]))
    B = pd.read_csv(f"{DIR}/summary.csv").rename(columns={KEY: "type"}).set_index(["type", "seed", "method"]); q = A.set_index(["type", "seed", "method"]); d = (q - B.loc[q.index, q.columns]).abs(); print("runs", len(q)); print(d.groupby(["type", "method"]).max().to_string()); print("largest difference", d.max().max(), "| certificates lost on a reduced trip", int(q.lost_reduced.sum()), round(time.time() - t0), "s")

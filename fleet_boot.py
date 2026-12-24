"""PROTOCOL.md, Extensions XVI, F4: 95 % intervals. Cars or weeks are drawn and the whole sequence is computed again. The forecasts are the saved ones.
python fleet_boot.py --inputs=L1 [--reps=1000]   ->  results/fleet/boot.csv (one line per type and draw; draw -1 is the real record)"""
import sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import fleet_core as F, fleet_eval as V
REPS = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--reps=")), 1000)); CARS = ["CUPRA_Born", "Smart_ED"] + V.D4; ONE = ["Renault_Zoe", "Tesla_Model_3", "Audi_e-tron"]; WEEK = np.timedelta64(7, "D")


def draw(r, p, g):
    """record of drawn cars (at their recorded times) or drawn calendar weeks (in calendar order, one after the other)"""
    if p in CARS: u, inv = np.unique(r["veh"], return_inverse=True)
    else: mon = pd.to_datetime(pd.Series(r["start"])).dt.to_period("W-SUN").dt.start_time.to_numpy(); u, inv = np.unique(mon, return_inverse=True)
    pick = np.sort(g.integers(0, len(u), len(u))); I = [np.flatnonzero(inv == q) for q in pick]; idx = np.concatenate(I); slot = np.repeat(np.arange(len(pick)), [len(i) for i in I])
    if p in CARS: return F.Rec(r, idx, r["start"][idx], r["end"][idx], slot)
    sh = u[0] + slot * WEEK - u[pick][slot]; x = F.Rec(r, idx, r["start"][idx] + sh, r["end"][idx] + sh, r["veh"][idx]); return x


def stats(x, p, lim):
    n = len(x.y)
    if p in ONE: x.order = x.k = np.arange(n)
    y, L = x.y, x.km > 20; A = []; C = []
    for e in range(3):
        a = {}
        for m in ("OQRNN", "CQRmix", "TCQR", "Simple", "Main"):
            lo, hi, lev = x.method(e, lim, m); f = F.follow(y, hi, x.order, x.k, lev, lim); cov = (y >= lo) & (y <= hi); a |= {f"cert|{m}": f[0].mean(), f"lost|{m}": f[2], f"over|{m}": np.maximum(hi - y, 0).mean(), f"miss|{m}": (y > hi).mean(), f"cover|{m}": cov.mean(), f"severe|{m}": (y - hi > 5).mean(), f"short|{m}": np.maximum(y - hi, 0).mean()}
            if L.any() and p in V.T7: a |= {f"lmiss|{m}": (y > hi)[L].mean(), f"lcover|{m}": cov[L].mean(), f"lover|{m}": np.maximum(hi - y, 0)[L].mean()}
        A.append(a); C += [dict(level=l, over=np.maximum(h - y, 0).mean(), cert=F.follow(y, h, x.order, x.k, v, lim)[0].mean(), miss=(y > h).mean()) for l in F.LEV for _, h, v in [x.go(e, lim, 1, 1, 0, (l, 0., 0.))]]
    a = pd.DataFrame(A).mean().to_dict(); c = pd.DataFrame(C).groupby("level").mean(); k = V.constant(c, a["over|Main"], a["cert|Main"], a["miss|Main"]); rate = y.sum() / x.km.sum()
    return a | {f"const_{q}": v for q, v in k.items()} | dict(km=(k["need"] - a["over|Main"]) / rate, km_mix=(a["over|CQRmix"] - a["over|Main"]) / rate, gain=a["cert|Main"] - k["cert_same_reserve"], more_same_miss=a["over|Main"] / k["reserve_same_miss"] - 1, saved=1 - a["over|Main"] / k["need"])


def job(a):
    p, b0, b1 = a; r = F.load(p); lim = F.limits(5 * len(r["y"]) if p in CARS else 3 * len(r["y"])); O = []
    for b in range(b0, b1): x = F.Rec(r) if b < 0 else draw(r, p, np.random.default_rng([16, V.ALL.index(p), b])); O.append(dict(type=p, draw=b, n=len(x.y)) | stats(x, p, lim))
    return O


if __name__ == "__main__":
    t0 = time.time(); J = [(p, -1, 0) for p in V.ALL] + [(p, b, min(b + 25, REPS)) for b in range(0, REPS, 25) for p in V.ALL]
    with ProcessPoolExecutor(7) as ex: D = pd.DataFrame(sum(ex.map(job, J, chunksize=1), []))
    D.to_csv(f"{V.OUT}boot{'' if REPS == 1000 else '_test'}.csv", index=False); print("done", REPS, "draws", round(time.time() - t0), "s")

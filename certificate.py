"""Extensions VI (PROTOCOL.md): anytime-valid trust certificate on the reserve-violation rate.
python certificate.py --sim | --real [--workers=4]"""
import sys, itertools
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import events

DELTA, TAU, CAP = 0.05, 0.10, 99.999
B = np.arange(1, 20) * 0.05                                # fixed grid, does not depend on tau
C = np.array([0.25, 0.5, 1, 2, 4, 8.0])
TAUS = np.arange(1, 1000) / 1000


def log_evidence(S, T, tau):
    """log K_T(tau): evidence that the average risk is below tau."""
    S, T, tau = np.broadcast_arrays(np.asarray(S, float), np.asarray(T, float), np.asarray(tau, float))
    z = S[..., None] * np.log1p(-B) - T[..., None] * np.log1p(-B * tau[..., None])
    m = z.max(-1)
    return m + np.log(np.exp(z - m[..., None]).mean(-1))


def log_alarm(S, T, tau):
    S, T = np.asarray(S, float), np.asarray(T, float)
    z = S[..., None] * np.log1p(C) - T[..., None] * np.log1p(C * tau)
    m = z.max(-1)
    return m + np.log(np.exp(z - m[..., None]).mean(-1))


def upper_bound(S, T):
    """U_T on a 0.001 grid (smallest tau with K_T(tau) >= 1/delta; 1 if none)."""
    ok = log_evidence(np.asarray(S)[:, None], np.asarray(T)[:, None], TAUS[None]) >= np.log(1 / DELTA)
    return np.where(ok.any(1), TAUS[ok.argmax(1)], 1.0)


def monitor(y, hi, tau=TAU):
    """Status after each completed trip, in the order of the ends. Trips with a full-range bound are skipped (predictable)."""
    o = events.events(y)[0]; y, hi = np.asarray(y)[o], np.asarray(hi)[o]
    info = hi < CAP
    miss = (y > hi) & info
    S, T = np.cumsum(miss), np.cumsum(info)
    cert = log_evidence(S, T, tau) >= np.log(1 / DELTA)
    alarm = log_alarm(S, T, tau) >= np.log(1 / DELTA)
    return S, T, cert, alarm


def summary(y, lo, hi, tau=TAU):
    S, T, cert, alarm = monitor(y, hi, tau)
    o = events.events(y)[0]; y, lo, hi = (np.asarray(z)[o] for z in (y, lo, hi))
    f = np.where(cert)[0]
    k = f[0] + 1 if len(f) else np.inf
    out = dict(n=len(y), first=k, held=np.nan, miss_after=np.nan, n_after=0, width_at=np.nan, end_cert=bool(cert[-1]),
               alarm=(np.where(alarm)[0][0] + 1) if alarm.any() else np.inf, miss=float(np.mean(y > hi)),
               U_end=float(upper_bound(S[-1:], T[-1:])[0]), skipped=int((hi >= CAP).sum()))
    if len(f) and k < len(y):
        aft = np.arange(len(y)) >= k
        out |= dict(held=cert[aft].mean(), miss_after=float((y > hi)[aft].mean()), n_after=int(aft.sum()))
    if len(f):
        out["width_at"] = float(np.median((hi - lo)[max(k - 20, 0):k]))
    return out


# ---------------------------------------------------------------- real streams
def load(level):
    argv, sys.argv = sys.argv, ["x", f"--inputs={level}"]
    g = {"events": events}
    exec(open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0], g)
    r = open("revision.py", encoding="utf-8").read()
    exec("import numpy as np, pandas as pd\n" + r[r.index("R_RES = 10.0"):r.index("# ------------------------------------------------------------------ methods on")], g)
    sys.argv = argv
    return g


def job(a):
    level, p = a
    g = load(level); calib, pid = g["calib"], g["pid"]
    r = g["RAW"][p]; y = r["y"]; rows, vrows, srows = [], [], []
    clip = lambda o: (np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100))
    for sd in g["SEEDS"]:
        o, sl, sh = r[f"o_{sd}"], r["src_lo"], r["src_hi"]
        c = lambda o=o, y=y, sl=sl, sh=sh, **k: calib(o[:, 0], o[:, 2], y, sl, sh, **k)
        M = {"A3 raw": clip(o), "RECAL": c(m0=0, aci=False), "ACI": c(m0=0, sym=True), "CQRmix": c(sym=True),
             "PID": pid(r, sd, y, 0.1, False), "TCQR no update": c(aci=False), "TCQR": c()}
        if level == "L1":
            of = r[f"of_{sd}"]
            M["FL-A3 raw"] = clip(of)
            M["FL-A3 + TCQR"] = c(o=of, sl=r[f"fl_src_lo_{sd}"], sh=r[f"fl_src_hi_{sd}"])
        for (m, (lo, hi)), tau in itertools.product(M.items(), (0.10, 0.15, 0.20)):
            rows.append(dict(level=level, platform=p, seed=sd, method=m, tau=tau, **summary(y, lo, hi, tau)))
        if level == "L1":
            for m in ("A3 raw", "TCQR"):
                for v in np.unique(r["veh"]):
                    k = r["veh"] == v
                    if k.sum() >= 44:
                        vrows.append(dict(platform=p, vehicle=v, seed=sd, method=m, **summary(y[k], M[m][0][k], M[m][1][k])))
            ys, os_ = r["y_stress"], r[f"o_stress_{sd}"]
            t0 = int(r["stress_start"])
            for m, (lo, hi) in {"A3 raw": clip(os_), "TCQR": c(o=os_, y=ys)}.items():
                _, _, cert, al = monitor(ys, hi)
                own = r["veh"] == str(r["stress_vehicle"])
                k = own & (np.arange(len(ys)) >= t0)
                srows.append(dict(platform=p, seed=sd, method=m, change_at=t0 + 1, cert_before=bool(cert[t0 - 1]),
                                  withdrawn=bool(cert[t0 - 1] and (~cert[t0:]).any()), alarm=bool(al[t0:].any()),
                                  miss_changed_vehicle=float((ys > hi)[k].mean())))
    return rows, vrows, srows


# ---------------------------------------------------------------- simulation (E24)
def streams(kind, tau, n, R, rng):
    t = np.arange(n)
    if kind == "constant":
        p = np.full(n, tau)
    elif kind == "drifting":                                 # risk starts high, so the running average is always >= tau
        p = np.where(t < n // 4, 1.5 * tau, tau)
    else:                                                    # bursts: 5 risky trips open every block of 20
        p = np.where(t % 20 < 5, 2.5 * tau, 0.5 * tau)
    ok = np.cumsum(p) / (t + 1) >= tau - 1e-12               # where the claim 'average < tau' is false
    return rng.random((R, n)) < p, ok, p


def sim_valid(a):
    from scipy.stats import beta
    kind, tau, n, R, seed = a
    rng = np.random.default_rng(seed)
    x, false_ok, p = streams(kind, tau, n, R, rng)
    S, T = np.cumsum(x, 1), np.arange(1, n + 1)
    tab = np.stack([log_evidence(np.arange(n + 1), k, tau) for k in T], 1) >= np.log(1 / DELTA)     # [S, T]
    cp = np.stack([beta.ppf(1 - DELTA, np.arange(n + 1) + 1, np.maximum(k - np.arange(n + 1), 1e-9)) for k in T], 1) < tau
    al = np.stack([log_alarm(np.arange(n + 1), np.full(n + 1, k), tau) for k in T], 1) >= np.log(1 / DELTA)
    j = np.arange(n)
    res = dict(kind=kind, tau=tau, cert=(tab[S, j] & false_ok).any(1).mean(), recheck_fixed=(cp[S, j] & false_ok).any(1).mean())
    safe = np.cumsum(p) / T <= tau + 1e-12                    # where an alarm would be false
    res["alarm"] = (al[S, j] & safe).any(1).mean() if safe.any() else np.nan
    return res


def sim_time(a):
    p, seed = a
    n, R = 1000, 4000
    x = np.random.default_rng(seed).random((R, n)) < p
    S = np.cumsum(x, 1); T = np.arange(1, n + 1)
    tab = np.stack([log_evidence(np.arange(n + 1), k, TAU) for k in T], 1) >= np.log(1 / DELTA)
    c = tab[S, np.arange(n)]
    first = np.where(c.any(1), c.argmax(1) + 1, np.inf)
    q = lambda z: np.quantile(first, z, method="higher")
    return dict(true_risk=p, median=q(.5), p90=q(.9), by70=(first <= 70).mean(), by200=(first <= 200).mean(), by500=(first <= 500).mean())


if __name__ == "__main__":
    nw = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--workers=")), "4"))
    with ProcessPoolExecutor(nw) as ex:
        if "--sim" in sys.argv:
            V = pd.DataFrame(ex.map(sim_valid, [(k, t, 861, 20000, 10 * i + j) for i, k in enumerate(("constant", "drifting", "bursty")) for j, t in enumerate((.10, .15, .20))]))
            H = pd.DataFrame(ex.map(sim_time, [(p, 100 + i) for i, p in enumerate((0, .01, .02, .03, .04, .045, .05, .06, .07, .08))]))
            V.to_csv("results/cert_sim_validity.csv", index=False); H.to_csv("results/cert_sim_time.csv", index=False)
            print(V.round(4).to_string()); print(H.round(3).to_string())
        if "--real" in sys.argv:
            PL = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]
            R = list(ex.map(job, [(l, p) for p in PL for l in ("L0", "L1", "L2")]))
            for i, f in enumerate(("streams", "vehicles", "driver_change")):
                pd.DataFrame(sum((r[i] for r in R), [])).to_csv(f"results/cert_{f}.csv", index=False)

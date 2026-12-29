"""Extensions V (PROTOCOL.md): revision analyses E15-E21 from the saved raw A3 quantiles.
Usage: python revision.py --inputs=L1      Writes results/revision_{L}.md and results/revision_{L}.json"""
import json, sys
import numpy as np, pandas as pd

_src = open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0]
exec(_src)          # L, PL, RAW, EXT, SEEDS, wq, calib, score, variants, ALPHA, M0, W, GAMMA

R_RES = 10.0
CEIL = 99.999
out, J = [], {}


# ------------------------------------------------------------------ E16 conformal PID (quantile tracker + log-tan integrator)
def _tan(x):
    return np.inf if x >= np.pi / 2 else (-np.inf if x <= -np.pi / 2 else np.tan(x))


def pid_tail(e, a, lr, q1, src_range, ev, csat=5.0, ki=10.0, burn=50):
    """Angelopoulos, Candes & Tibshirani (2023), reference code `quantile_integrator_log`, no scorecaster.
    e: signed scores of this tail; ev: events (order of the arrivals, trips ended at each departure); a: target miss rate of the tail; returns q_t used at trip t."""
    q = np.zeros(len(e))
    now = qt = q1
    miss, seen = 0.0, []

    def depart(t):
        q[t] = now

    def arrive(t):
        nonlocal now, qt, miss
        m = float(e[t] > q[t])
        miss += m
        seen.append(e[t])
        win = np.array(seen[-burn:])
        rng_ = (win.max() - win.min()) if len(win) >= 2 else src_range
        grad = a if not m else -(1 - a)
        qt = qt - lr * rng_ * grad
        k = len(seen)                                     # number of observed trips
        now = qt + ki * _tan((miss - k * a) * np.log(k + 1) / (csat * (k + 1)))
    events.replay(*ev, depart, arrive)
    return q


def pid(r, sd, y, lr, warm):
    o = r[f"o_{sd}"]
    lo_b, hi_b = o[:, 0], o[:, 2]
    ev = events.events(y); y = np.asarray(y)
    e_lo, e_hi = lo_b - y, y - hi_b
    s_lo, s_hi = r["src_lo"], r["src_hi"]
    a = ALPHA / 2
    q1l = np.quantile(s_lo, 1 - a) if warm else 0.0
    q1h = np.quantile(s_hi, 1 - a) if warm else 0.0
    ql = pid_tail(e_lo, a, lr, q1l, np.ptp(s_lo), ev)
    qh = pid_tail(e_hi, a, lr, q1h, np.ptp(s_hi), ev)
    lo = np.clip(np.nan_to_num(lo_b - ql, neginf=-10, posinf=100), -10, 100)
    hi = np.clip(np.nan_to_num(hi_b + qh, neginf=-10, posinf=100), -10, 100)
    return lo, hi


# ------------------------------------------------------------------ methods on the same A3 band
def methods(r, sd, y):
    o = r[f"o_{sd}"]
    lo_b, hi_b, sl, sh = o[:, 0], o[:, 2], r["src_lo"], r["src_hi"]
    M = {
        "A3 raw band": (np.clip(lo_b, -10, 100), np.clip(hi_b, -10, 100)),
        "Source-only CQR": calib(lo_b, hi_b, y, sl, sh, use_target=False, aci=False),
        "RECAL (target-only)": calib(lo_b, hi_b, y, sl, sh, m0=0, aci=False),
        "ACI (target-only, symmetric)": calib(lo_b, hi_b, y, sl, sh, m0=0, sym=True),
        "CQRmix (= TCQR, tails pooled)": calib(lo_b, hi_b, y, sl, sh, sym=True),
        "TCQR without source scores": calib(lo_b, hi_b, y, sl, sh, m0=0),
        "TCQR without online update": calib(lo_b, hi_b, y, sl, sh, aci=False),
        "TCQR": calib(lo_b, hi_b, y, sl, sh),
    }
    for lr in (1.0, 0.5, 0.1, 0.05):
        for warm in (False, True):
            M[f"Conformal PID lr={lr} {'source start' if warm else 'zero start'}"] = pid(r, sd, y, lr, warm)
    return M


def trip_outcomes(y, lo, hi):
    full = hi >= CEIL
    return dict(cover=((y >= lo) & (y <= hi)).astype(float), upper=(y > hi).astype(float),
                wink=np.minimum((hi - lo) + 2 / ALPHA * ((lo - y) * (y < lo) + (y - hi) * (y > hi)), 2000),
                width=hi - lo, full=full.astype(float), short=np.maximum(y - hi, 0), over=np.maximum(hi - y, 0),
                infeasible=(hi > 100 - R_RES).astype(float))


def collect(fn):
    """fn(r, sd, y) -> {method: (lo, hi)}; returns per[method][platform] = dict of seed-mean per-trip arrays,
    plus per-seed summaries."""
    per, seedsum = {}, {}
    for p in PL:
        r = RAW[p]; y = r["y"]
        for sd in SEEDS:
            for m, (lo, hi) in fn(r, sd, y).items():
                oc = trip_outcomes(y, lo, hi)
                per.setdefault(m, {}).setdefault(p, []).append(oc)
                f20 = oc["full"][:20] > 0
                c20 = oc["cover"][:20]
                s = dict(coverage=oc["cover"].mean(), first20=c20.mean(),
                         first20_nofull=c20[~f20].mean() if (~f20).any() else np.nan,
                         winkler=oc["wink"].mean(), upper_miss=oc["upper"].mean(), width=oc["width"].mean(),
                         full_all=oc["full"].sum(), full_first20=f20.sum(), severe=(oc["short"] > 5).mean(),
                         shortfall=oc["short"].mean(), over=oc["over"].mean(), infeasible=oc["infeasible"].mean())
                seedsum.setdefault(m, {}).setdefault(p, []).append(s)
    return per, seedsum


def summarise(seedsum):
    rows = {}
    for m, d in seedsum.items():
        pm = {p: pd.DataFrame(v).mean() for p, v in d.items()}           # seed mean per platform
        P = pd.DataFrame(pm).T
        rows[m] = dict(coverage=P.coverage.mean(), worst_platform=P.coverage.min(), first20=P.first20.mean(),
                       first20_excl_fullrange=P.first20_nofull.mean(), winkler=P.winkler.mean(),
                       upper_miss=P.upper_miss.mean(), width=P.width.mean(),
                       full_range_all=P.full_all.sum(), full_range_first20=P.full_first20.sum(),
                       severe=P.severe.mean(), shortfall=P.shortfall.mean(), over_reservation=P.over.mean(),
                       infeasible_share=P.infeasible.mean())
    return pd.DataFrame(rows).T


per, seedsum = collect(methods)
S = summarise(seedsum)
mae = np.mean([np.mean([np.abs(RAW[p]["y"] - RAW[p][f"o_{sd}"][:, 1]).mean() for sd in SEEDS]) for p in PL])
out.append(f"# Revision analyses (Extensions V), inputs {L}\n\nA3 MAE (3 seeds, macro): {mae:.3f}. "
           "Full-range counts are summed over the six platforms and averaged over seeds.\n")
pid_rows = [m for m in S.index if m.startswith("Conformal PID")]
best_pid = S.loc[pid_rows].assign(g=lambda d: (d.coverage - .9).abs() + d.winkler / 1000).sort_values("g").index[0]
cols = ["coverage", "worst_platform", "first20", "first20_excl_fullrange", "winkler", "upper_miss", "width",
        "full_range_all", "full_range_first20"]
out.append("## E15/E17 calibrators on the same A3 band (3 seeds, macro)\n" + S[cols].round(3).to_markdown())
out.append(f"\nConformal PID setting closest to target (chosen on the TEST results, favours PID): **{best_pid}**\n")
out.append("## E19/E20 reserve decisions under SOC_start = R + upper bound (3 seeds, macro)\n"
           + S[["upper_miss", "severe", "shortfall", "over_reservation", "infeasible_share"]].round(4).to_markdown())
J["E15"] = S.round(4).to_dict(orient="index"); J["best_pid"] = best_pid


# ------------------------------------------------------------------ E20 three-seed paired block bootstrap
def seedmean(m, p):
    return {k: np.mean([s[k] for s in per[m][p]], 0) for k in ("cover", "upper", "wink")}


def boot3(a_m, b_m, B=2000):
    rng = np.random.default_rng(1)
    dw, dg, du = np.zeros(B), np.zeros(B), np.zeros(B)
    for p in PL:
        blk = np.array(EXT[p]["meta"]["block"]); ub = np.unique(blk)
        idx = {b: np.where(blk == b)[0] for b in ub}
        a, b_ = seedmean(a_m, p), seedmean(b_m, p)
        for k in range(B):
            ii = np.concatenate([idx[x] for x in rng.choice(ub, len(ub))])
            dw[k] += (a["wink"][ii].mean() - b_["wink"][ii].mean()) / len(PL)
            dg[k] += (abs(a["cover"][ii].mean() - .9) - abs(b_["cover"][ii].mean() - .9)) / len(PL)
            du[k] += (a["upper"][ii].mean() - b_["upper"][ii].mean()) / len(PL)
    f = lambda x: f"{x.mean():+.3f} [{np.quantile(x, .025):+.3f}, {np.quantile(x, .975):+.3f}]"
    return {"d Winkler": f(dw), "d |coverage-0.9|": f(dg), "d upper miss (= violation)": f(du)}


cmp = {f"TCQR minus {m}": boot3("TCQR", m) for m in
       ("A3 raw band", "RECAL (target-only)", "ACI (target-only, symmetric)", "CQRmix (= TCQR, tails pooled)",
        "Source-only CQR", best_pid)}
out.append("\n## E20 paired block bootstrap, per-trip outcomes averaged over 3 seeds (mean [95% CI]; negative = TCQR lower)\n"
           + pd.DataFrame(cmp).T.to_markdown())
J["E20_boot"] = cmp

ci = {}
rng = np.random.default_rng(2)
for m in ("A3 raw band", "TCQR"):
    for p in PL:
        c = seedmean(m, p)["cover"]
        blk = np.array(EXT[p]["meta"]["block"]); ub = np.unique(blk)
        idx = {b: np.where(blk == b)[0] for b in ub}
        bs = [c[np.concatenate([idx[x] for x in rng.choice(ub, len(ub))])].mean() for _ in range(2000)]
        ci.setdefault(p, {})[m] = f"{c.mean():.3f} [{np.quantile(bs, .025):.3f}, {np.quantile(bs, .975):.3f}]"
out.append("\n## E20 per-platform coverage with 95% block-bootstrap intervals (3-seed mean)\n"
           + pd.DataFrame(ci).T.to_markdown())
J["E20_platform_ci"] = ci

# ------------------------------------------------------------------ E21 bound sizes
bt = {p: dict(trips=len(RAW[p]["y"]), thm1_bound=(1 - ALPHA / 2 + GAMMA) / (GAMMA * len(RAW[p]["y"])),
              thm2_excess_pp=(110 - 0 + 1 * 20) / (1 * len(RAW[p]["y"]))) for p in PL}
out.append("\n## E21 bound sizes (Theorem 1: max |avg miss - alpha/2|; Theorem 2: max excess over beta, pp)\n"
           + pd.DataFrame(bt).T.round(3).to_markdown())
J["E21"] = bt

# ------------------------------------------------------------------ Figure 7 facts (seed 0): upper offset start and settling
f7 = {}
for p in PL:
    r = RAW[p]; y = r["y"]; o = r["o_0"]
    lo, hi = calib(o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])
    off = hi - np.clip(o[:, 2], -10, 100)
    fin = hi < CEIL
    late = np.median(off[20:60][fin[20:60]]) if len(y) > 25 else np.nan
    f7[p] = dict(first_offset=off[0], max_offset_first20=off[:20][fin[:20]].max(), median_offset_trips21_60=late,
                 full_range_trips=int((~fin).sum()))
out.append("\n## Figure 7 facts (seed 0, finite offsets only, pp)\n" + pd.DataFrame(f7).T.round(2).to_markdown())
J["fig7"] = f7

# ------------------------------------------------------------------ E18 sensitivity (TCQR, one setting at a time)
g = globals()
sens = {}
for name, vals in (("m0", (5, 10, 20, 50, 100)), ("W", (50, 100, 200, 500)), ("gamma", (0.005, 0.01, 0.02, 0.05))):
    for v in vals:
        if name == "W":
            g["W"] = v
        if name == "gamma":
            g["GAMMA"] = v
        m0 = v if name == "m0" else 20
        _, ss = collect(lambda r, sd, y: {"TCQR": calib(r[f"o_{sd}"][:, 0], r[f"o_{sd}"][:, 2], y, r["src_lo"],
                                                        r["src_hi"], m0=m0)})
        row = summarise(ss).loc["TCQR"]
        sens[f"{name} = {v}"] = row[["coverage", "worst_platform", "first20", "first20_excl_fullrange", "winkler",
                                     "upper_miss", "full_range_first20"]]
        g["W"], g["GAMMA"] = 200, 0.01
out.append("\n## E18 sensitivity of TCQR (3 seeds, macro)\n" + pd.DataFrame(sens).T.round(3).to_markdown())
J["E18"] = pd.DataFrame(sens).T.round(4).to_dict(orient="index")

open(f"results/revision_{L}.md", "w", encoding="utf-8").write("\n".join(out))
json.dump(J, open(f"results/revision_{L}.json", "w"), indent=1, default=float)
print("\n".join(out))

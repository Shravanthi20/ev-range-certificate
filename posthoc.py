"""Post-hoc analyses E6-E11 (PROTOCOL.md, Extensions III) from the saved raw A3 quantiles.
Usage: python posthoc.py --inputs=L1"""
import json, sys
import numpy as np, pandas as pd
import events
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

L = next(a.split("=")[1] for a in sys.argv if a.startswith("--inputs="))
ALPHA, M0, W, GAMMA, LAMBDA = 0.10, 20, 200, 0.01, 0.25
SEEDS = (0, 1, 2)
PART = f"results/ext_partial_{L}"
PL = ["BMW_i3", "Leaf_EV", "PHEV_1.4L", "PHEV_1.5L", "PHEV_1.8L", "PHEV_2.0L"]
RAW = {p: dict(np.load(f"{PART}/{p}_raw.npz", allow_pickle=True)) for p in PL}
for _r in RAW.values():                                                     # outcomes carry the order of the arrivals (events.py)
    for _k in ("y", "y_stress"):
        _r[_k] = events.Stream(_r[_k], _r["order"], _r["ended"])
EXT = {p: json.load(open(f"{PART}/{p}.json")) for p in PL}
out = []


def wq(scores, weights, level):
    """Weighted quantile with the test point's unit mass at +inf (non-exchangeable conformal)."""
    if level >= 1:
        return np.inf
    if level <= 0:
        return -np.inf
    o = np.argsort(scores)
    cw = np.cumsum(weights[o]) / (weights.sum() + 1.0)
    k = np.searchsorted(cw, level)
    return np.inf if k >= len(o) else scores[o][k]


def calib(lo_b, hi_b, y, src_lo, src_hi, alpha=ALPHA, sig_src=None, sig_t=None, key_src=None, key_t=None,
          veh=None, m0=M0, use_target=True, aci=True, sym=False):
    """General online calibration of a quantile band. Covers TCQR, -G (key = temperature band),
    -P (physics scale), -V (veh = vehicle ids, hierarchical weights), CQRmix (sym), source-only, target-only."""
    n = len(y)
    s_src = np.ones(len(src_lo)) if sig_src is None else sig_src
    s_t = np.ones(n) if sig_t is None else sig_t
    e_lo_src, e_hi_src = src_lo / s_src, src_hi / s_src
    e_lo_t, e_hi_t = (lo_b - y) / s_t, (y - hi_b) / s_t
    if sym:
        e_lo_src = e_hi_src = np.maximum(e_lo_src, e_hi_src)
        e_lo_t = e_hi_t = np.maximum(e_lo_t, e_hi_t)
    kt = np.zeros(n, int) if key_t is None else key_t
    ks = np.zeros(len(src_lo), int) if key_src is None else key_src
    a = {}
    lo, hi = np.zeros(n), np.zeros(n)
    hist = {}
    order, ended = events.events(y); y = np.asarray(y)

    def depart(i):
        k = veh[i] if veh is not None else kt[i]
        a.setdefault(k, [alpha / 2, alpha / 2] if not sym else [alpha, alpha])
        # target scores and weights
        if use_target:
            if veh is not None:
                own = hist.get(k, [])[-W:]
                oth = [j for kk, v in hist.items() if kk != k for j in v[-W:]]
                idx = np.array(own + oth, int)
                wt = np.r_[np.ones(len(own)), np.full(len(oth), LAMBDA)]
            else:
                idx = np.array(hist.get(k, [])[-W:], int)
                wt = np.ones(len(idx))
        else:
            idx, wt = np.array([], int), np.array([])
        ss = (ks == kt[i]) if key_src is not None else np.ones(len(ks), bool)
        if key_src is not None and ss.sum() < 10:
            ss = np.ones(len(ks), bool)
        ws = np.full(ss.sum(), m0 / max(ss.sum(), 1)) if m0 > 0 else np.zeros(0)
        cs = []
        for tail, (es, et) in enumerate(((e_lo_src, e_lo_t), (e_hi_src, e_hi_t))):
            sc = np.r_[es[ss] if m0 > 0 else np.zeros(0), et[idx]]
            w = np.r_[ws, wt]
            lev = 1 - a[k][tail]
            c = wq(sc, w, lev) if len(sc) else (np.inf if lev > 0 else -np.inf)
            cs.append(float(np.clip(c, -1e3, 1e3)))
        lo[i], hi[i] = lo_b[i] - cs[0] * s_t[i], hi_b[i] + cs[1] * s_t[i]

    def arrive(i):
        k = veh[i] if veh is not None else kt[i]
        if aci:
            if sym:
                m = float(not lo[i] <= y[i] <= hi[i])
                a[k] = [a[k][0] + GAMMA * (alpha - m)] * 2
            else:
                a[k][0] += GAMMA * (alpha / 2 - float(y[i] < lo[i]))
                a[k][1] += GAMMA * (alpha / 2 - float(y[i] > hi[i]))
        hist.setdefault(k, []).append(i)
    events.replay(order, ended, depart, arrive)
    return np.clip(lo, -10, 100), np.clip(hi, -10, 100)


def score(y, lo, hi, alpha=ALPHA):
    wid = hi - lo
    wink = np.minimum(wid + 2 / alpha * ((lo - y) * (y < lo) + (y - hi) * (y > hi)), 2000)
    return dict(cover=((y >= lo) & (y <= hi)).astype(float), wink=wink, width=wid, upper=(y > hi).astype(float))


def variants(r, sd, y, alpha=ALPHA, which=None):
    o = r[f"o_{sd}"]
    lo_b, hi_b = o[:, 0], o[:, 2]
    base = dict(y=y)
    V = {
        "A3 raw band": lambda: (np.clip(lo_b, -10, 100), np.clip(hi_b, -10, 100)),
        "Source-only CQR": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, use_target=False, aci=False),
        "Target-only recal": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, m0=0, aci=False),
        "CQRmix": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, sym=True),
        "TCQR": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha),
        "TCQR-G": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, key_src=r["g_src"], key_t=r["g_t"]),
        "TCQR-P": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, sig_src=r["sig_src"], sig_t=r["sig_t"]),
        "TCQR-V": lambda: calib(lo_b, hi_b, y, r["src_lo"], r["src_hi"], alpha, veh=r["veh"]),
    }
    return {k: V[k]() for k in (which or V)}


# ------------------------------------------------------------------ E6/E7 main table at alpha = 0.10
MAIN = ["A3 raw band", "TCQR", "TCQR-G", "TCQR-P", "TCQR-V"]
per = {m: {p: [] for p in PL} for m in MAIN}
for p in PL:
    r = RAW[p]; y = r["y"]
    for sd in SEEDS:
        for m, (lo, hi) in variants(r, sd, y, which=MAIN).items():
            per[m][p].append(score(y, lo, hi))


def cells(p):
    meta = EXT[p]["meta"]
    t = pd.qcut(pd.Series(meta["oat_c"]).rank(method="first"), 3, labels=False).to_numpy()
    d = pd.qcut(pd.Series(meta["dist_km"]).rank(method="first"), 3, labels=False).to_numpy()
    return [np.where((t == i) & (d == j))[0] for i in range(3) for j in range(3)]


CELLS = {p: [c for c in cells(p) if len(c) >= 10] for p in PL}
rows = {}
for m in MAIN:
    agg = {k: [] for k in ("picp", "mpiw", "winkler", "upper_miss", "first20", "worst_cell", "cell_gap")}
    worst_plat = []
    for p in PL:
        S = per[m][p]
        cov = np.mean([s["cover"].mean() for s in S]); worst_plat.append(cov)
        agg["picp"].append(cov)
        agg["mpiw"].append(np.mean([s["width"].mean() for s in S]))
        agg["winkler"].append(np.mean([s["wink"].mean() for s in S]))
        agg["upper_miss"].append(np.mean([s["upper"].mean() for s in S]))
        agg["first20"].append(np.mean([s["cover"][:20].mean() for s in S]))
        cv = [np.array([s["cover"][c].mean() for c in CELLS[p]]) for s in S]
        agg["worst_cell"].append(np.mean([x.min() for x in cv]))
        agg["cell_gap"].append(np.mean([np.abs(x - 0.9).mean() for x in cv]))
    rows[m] = {k: np.mean(v) for k, v in agg.items()} | {"worst_platform": min(worst_plat)}
T1 = pd.DataFrame(rows).T
out.append(f"### E6/E7 at alpha=0.10, inputs {L} (3 seeds, macro over platforms)\n" + T1.round(3).to_markdown())

# ------------------------------------------------------------------ E10 worst-cell reference under perfect calibration
rng = np.random.default_rng(0)
sims_w, sims_g = np.zeros(10000), np.zeros(10000)
for p in PL:
    n = np.array([len(c) for c in CELLS[p]])
    cov = rng.binomial(n, 0.9, size=(10000, len(n))) / n
    sims_w += cov.min(1) / len(PL); sims_g += np.abs(cov - 0.9).mean(1) / len(PL)
out.append(f"\n### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)\n"
           f"expected worst cell {sims_w.mean():.3f} (95% band {np.quantile(sims_w, .025):.3f}-{np.quantile(sims_w, .975):.3f}); "
           f"expected mean |gap| {sims_g.mean():.3f} (95% band {np.quantile(sims_g, .025):.3f}-{np.quantile(sims_g, .975):.3f})")


# ------------------------------------------------------------------ paired block bootstrap vs TCQR (seed 0)
def boot(ref, m, B=2000):
    rng = np.random.default_rng(1)
    dw, dg, du = np.zeros(B), np.zeros(B), np.zeros(B)
    for p in PL:
        blk = np.array(EXT[p]["meta"]["block"]); ub = np.unique(blk)
        idx = {b: np.where(blk == b)[0] for b in ub}
        a, b_ = per[ref][p][0], per[m][p][0]
        for k in range(B):
            ii = np.concatenate([idx[x] for x in rng.choice(ub, len(ub))])
            dw[k] += (a["wink"][ii].mean() - b_["wink"][ii].mean()) / len(PL)
            dg[k] += (abs(a["cover"][ii].mean() - .9) - abs(b_["cover"][ii].mean() - .9)) / len(PL)
            du[k] += (a["upper"][ii].mean() - b_["upper"][ii].mean()) / len(PL)
    q = lambda x: f"[{np.quantile(x, .025):.3f}, {np.quantile(x, .975):.3f}]"
    return {"dWinkler": q(dw), "d|cov-.9|": q(dg), "dUpperMiss": q(du)}


bt = {f"{m} minus TCQR": boot(m, "TCQR") for m in ("TCQR-P", "TCQR-V", "TCQR-G")}
bt["TCQR-P minus A3 raw band"] = boot("TCQR-P", "A3 raw band")
out.append("\n### Paired block bootstrap 95% CIs (negative = first method better)\n" + pd.DataFrame(bt).T.to_markdown())

# ------------------------------------------------------------------ E8 driver-change stress test
st = {m: {"cov50": [], "upper50": [], "recover": []} for m in ("A3 raw band", "TCQR", "TCQR-V")}
for p in PL:
    r = RAW[p]; ys = r["y_stress"]
    v, s0 = str(r["stress_vehicle"]), int(r["stress_start"])
    after = np.where((r["veh"] == v) & (np.arange(len(ys)) >= s0))[0][:50]
    for sd in SEEDS:
        o = r[f"o_stress_{sd}"]
        res = {"A3 raw band": (np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100)),
               "TCQR": calib(o[:, 0], o[:, 2], ys, r["src_lo"], r["src_hi"]),
               "TCQR-V": calib(o[:, 0], o[:, 2], ys, r["src_lo"], r["src_hi"], veh=r["veh"])}
        for m, (lo, hi) in res.items():
            up = (ys[after] > hi[after]).astype(float)
            st[m]["cov50"].append(((ys[after] >= lo[after]) & (ys[after] <= hi[after])).mean())
            st[m]["upper50"].append(up.mean())
            roll = [up[j - 10:j].mean() for j in range(10, len(up) + 1)]
            rec = next((j for j, x in zip(range(10, len(up) + 1), roll) if x <= 0.10), np.nan)
            st[m]["recover"].append(rec)
ST = pd.DataFrame({m: {"coverage, 50 trips after change": np.mean(d["cov50"]),
                       "upper miss, 50 trips after change": np.mean(d["upper50"]),
                       "trips until 10-trip upper miss <= 0.10 (median)": np.nanmedian(d["recover"]),
                       "never recovered (share of platform-seeds)": np.mean(np.isnan(d["recover"]))}
                   for m, d in st.items()}).T
out.append("\n### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)\n"
           + ST.round(3).to_markdown())

# ------------------------------------------------------------------ E9 decision Pareto
ALPHAS = (0.02, 0.04, 0.06, 0.10, 0.14, 0.20, 0.30)
SOCS = np.array([15, 20, 25, 30, 35, 40.0])
R = 10.0
PM = ["Source-only CQR", "Target-only recal", "CQRmix", "TCQR", "TCQR-G"]


def decide(y, hi):
    charge = SOCS[None, :] - hi[:, None] < R
    short = SOCS[None, :] - y[:, None] < R
    return (~charge & short).mean(), (charge & ~short).mean()


par = []
for p in PL:
    r = RAW[p]; y = r["y"]
    for sd in SEEDS:
        v, u = decide(y, np.clip(r[f"o_{sd}"][:, 2], -10, 100))
        par.append(dict(method="A3 raw band", alpha=0.10, platform=p, seed=sd, violation=v, unnecessary=u))
        for al in ALPHAS:
            for m, (lo, hi) in variants(r, sd, y, al, which=PM).items():
                v, u = decide(y, hi)
                par.append(dict(method=m, alpha=al, platform=p, seed=sd, violation=v, unnecessary=u))
P = pd.DataFrame(par).groupby(["method", "alpha"])[["violation", "unnecessary"]].mean().reset_index()
P.to_csv(f"results/pareto_{L}.csv", index=False)
out.append(f"\n### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)\n" + P.round(4).to_markdown(index=False))

COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2"]
fig, ax = plt.subplots(figsize=(6.2, 4.2), dpi=200)
for c, m in zip(COL, PM):
    d = P[P.method == m].sort_values("alpha")
    ax.plot(100 * d.unnecessary, 100 * d.violation, "-o", color=c, lw=2, ms=4, label=m)
d = P[P.method == "A3 raw band"]
ax.plot(100 * d.unnecessary, 100 * d.violation, "s", color="#191919", ms=7, label="A3 raw band (fixed)")
ax.set_xlabel("unnecessary pre-trip charging (% of trip x start-SOC cases)", fontsize=8, color="#666666")
ax.set_ylabel("reserve violations (%)", fontsize=8, color="#666666")
ax.set_title(f"Safety vs. unnecessary charging as alpha varies (inputs {L})", fontsize=9, loc="left", color="#191919")
for s_ in ("top", "right"):
    ax.spines[s_].set_visible(False)
ax.tick_params(labelsize=7.5, colors="#666666"); ax.grid(color="#eeeeee", lw=0.6)
ax.legend(fontsize=7, frameon=False)
fig.tight_layout(); fig.savefig(f"results/fig/pareto_{L}.png"); plt.close(fig)

txt = "\n".join(out)
open(f"results/posthoc_{L}.md", "w", encoding="utf-8").write(txt)
print(txt)

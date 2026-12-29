"""Figures of the IEEE version (vector PDF). Run from soc_study/: python paper/make_figures_ieee.py"""
import sys; sys.path.insert(0, ".")
import json, os, re
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import certificate as K, earned as Q, earned_eval as V
src = open("paper/make_figures.py", encoding="utf-8").read()
OUT = os.environ.get("FIG_OUT", "paper/latex_ieee_ojvt/figures")
exec(src[src.index("PL = "):src.index("# ----", src.index("def arrow"))])          # palette, data, box and arrow helpers
plt.rcParams.update({"font.serif": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5,
                     "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "pdf.fonttype": 42, "savefig.pad_inches": 0.02, "xtick.color": INK, "ytick.color": INK})
COL, FULL = 3.45, 7.1
g = K.load("L1"); cal = g["calib"]
SCALE, PNG = float(os.environ.get("FIG_SCALE", 1)), os.environ.get("FIG_PNG")          # narrower page (MDPI): smaller wide figures, same font size
_sub = plt.subplots
plt.subplots = lambda *a, figsize, **k: _sub(*a, figsize=(figsize[0] * SCALE, figsize[1] * (SCALE + 1) / 2) if figsize[0] > 5 else figsize, **k)
def save(f, n):
    f.savefig(f"{OUT}/{n}.pdf")
    if PNG: f.savefig(f"{PNG}/{n}.png", dpi=600)
    plt.close(f)
def runs(r, s=0):
    o, y = r[f"o_{s}"], r["y"]; H = Q.spare_table(len(y)); T = cal(o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])[1]; E, lev = Q.earned(o[:, 2], y, r["src_hi"], H, **V.SET)
    return np.clip(o[:, 2], -10, 100), T, E, lev
TEST = {"VW_ID3": "final_test", "CUPRA_Born": "final_test", "Renault_Zoe": "zoe_test", "Tesla_Model_3": "tesla_test"}; TL = {"VW_ID3": "VW ID.3", "CUPRA_Born": "CUPRA Born", "Renault_Zoe": "Renault Zoe", "Tesla_Model_3": "Tesla Model 3"}
D = {p: g["RAW"][p] for p in PL} | {p: dict(np.load(f"results/{d}/{p}.npz")) for p, d in TEST.items()}

# 1 departure decision (schematic)
fig, ax = plt.subplots(figsize=(COL, 1.45)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(2, 51); fig.subplots_adjust(0, 0, 1, 1)
y0, h = 25, 11
for a, b, c, t in ((2, 22, "#e3e3e3", "reserve $R$"), (22, 41, "#fdf4dc", "margin"), (41, 86, "#e8f1fc", r"upper forecast $\hat{u}_t$")):
    ax.add_patch(Rectangle((a, y0), b - a, h, fc=c, ec=INK, lw=.8)); ax.text((a + b) / 2, y0 + h / 2, t, ha="center", va="center", fontsize=7.8)
ax.annotate("", (22, 42), (86, 42), arrowprops=dict(arrowstyle="<->", color=BLUE, lw=1.1)); ax.text(54, 45, r"upper bound $\beta_t$ on the SOC used", ha="center", fontsize=7.8)
ax.text(2, 45, "empty", fontsize=7.5, color=MUTED, style="italic"); ax.text(99, 45, "at departure", fontsize=7.5, color=MUTED, style="italic", ha="right", va="bottom")
for y, x, c, t in ((17, 33, GREEN, "no miss"), (7, 13, ORANGE, "miss")):
    ax.annotate("", (x, y), (86, y), arrowprops=dict(arrowstyle="->", color=c, lw=1.5)); ax.text(88, y, t, va="center", fontsize=7.8)
ax.plot([22, 22], [3, 40], color=INK, lw=.8, ls=":"); save(fig, "fig_decision")

# 2 framework: same drawing as before at full width
b = src[src.index("fig, ax = plt.subplots(figsize=(6.0, 3.55))"):src.index("# ----", src.index("fig1_framework.png"))]
b = b.replace("(6.0, 3.55)", "(FULL, 3.75)").replace("online QRNN,\\nLightGBM or NGBoost", "online QRNN,\\nLightGBM or NGBoost").replace('fig.savefig(f"{OUT}/fig1_framework.png"); plt.close(fig)', 'save(fig, "fig_framework")')
for o_, n_ in (("Source trips", "Training trips"), ("Source scores", "Training scores"), ("source scores + last", "training scores + last"), ("200 target scores", "200 new scores"), ("each tail separately", "each end separately"), ("route, ETA, elevation", "route, duration, elevation"), ("tail level", "miss level"), ("upper-tail level", "upper miss level")): assert o_ in b or o_ == "upper-tail level", o_; b = b.replace(o_, n_)
b = b.replace("upper-miss level", "miss level")
def box(ax, x, y, w, h, title, text, fc, ec, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h - .022, title, ha="center", va="top", fontsize=9, fontweight="bold", color=INK); ax.text(x + w / 2, y + .022, text, ha="center", va="bottom", fontsize=8.4, color=INK, linespacing=1.2)
exec(re.sub(r"fontsize=(6\.8|7\.4)", "fontsize=8.4", b))

# 3 evaluation protocol
NEW = {"Audi_e-tron": "results/etron_test/", "Smart_ED": "results/rwth_test/", "iMiEV_iOn": "results/rwth_test/"}; NEWT = {"Audi_e-tron": "Audi e-tron", "Smart_ED": "Smart ED", "iMiEV_iOn": "i-MiEV/iOn"}; NN = {p: len(np.load(f"{d}{p}.npz")["y"]) for p, d in NEW.items()}; NAUDI = NN["Audi_e-tron"]; two = lambda f: pd.concat([pd.read_csv(f"results/{d}/{f}.csv") for d in ("etron_test", "rwth_test")])
fig, ax = plt.subplots(figsize=(FULL, 1.0)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(.17, .83); fig.subplots_adjust(0, 0, 1, 1); GR = "#f3f3f3"
S = [("Development", "6 types,\n2475 trips;\none left out", LB, BLUE), ("Settings fixed", "certificate,\nearned margin", GR, GREY), ("Test 1", "VW ID.3,\nCUPRA Born;\n1807 trips", LG, GREEN), ("Extension fixed", "margin for\nlong trips", GR, GREY), ("Test 2", "Renault Zoe;\n374 trips", LG, GREEN), ("Test 3", "Tesla\nModel 3;\n1556 trips", LG, GREEN), ("Data corrected", "13 trips; all\nruns repeated", LY, YELLOW), ("Second study", "79 cars;\n7524 drives", LG, GREEN), ("Test 4", f"Audi e-tron;\n{NAUDI} trips", LG, GREEN), ("Test 5", f"Smart ED,\ni-MiEV/iOn;\n{NN['Smart_ED'] + NN['iMiEV_iOn']} trips", LG, GREEN)]
W5 = .0905; gap = (1 - .006 - len(S) * W5) / (len(S) - 1)
for i, (t, s, f, e) in enumerate(S):
    x_ = .003 + i * (W5 + gap); ax.add_patch(FancyBboxPatch((x_, .2), W5, .6, boxstyle="round,pad=0,rounding_size=0.01", fc=f, ec=e, lw=1.2, mutation_aspect=4))
    ax.text(x_ + W5 / 2, .7, t, ha="center", va="center", fontsize=6.4, fontweight="bold"); ax.text(x_ + W5 / 2, .41, s, ha="center", va="center", fontsize=6.9, linespacing=1.2)
    if i: arrow(ax, (x_ - gap, .5), (x_, .5))
save(fig, "fig_protocol")

# 4 certificate boundary and level rule
n = 500; H = Q.spare_table(n, jmax=60); T = np.arange(n + 1); B = H[0]; fig, ax = plt.subplots(1, 2, figsize=(COL, 1.75), gridspec_kw=dict(width_ratios=[1.45, 1]))
ax[0].step(T + 1, np.where(B >= 0, B, np.nan), where="post", color=BLUE, lw=1.6); ax[0].fill_between(T + 1, 0, np.maximum(B, 0), step="post", color=LB); ax[0].plot(T + 1, .1 * (T + 1), color=ORANGE, ls="--", lw=1.1)
ax[0].text(330, 6, "certified", fontsize=7.5); ax[0].text(210, 34, "10% of trips", fontsize=7.5, ha="right"); ax[0].set_xlim(0, n); ax[0].set_ylim(0, 50); ax[0].set_xlabel("Trips completed"); ax[0].set_ylabel("Misses"); ax[0].set_title("(a)", fontsize=8)
hh = np.arange(-1, 7); ax[1].plot(hh, .02 + .06 * np.clip(hh / 4, 0, 1), "-o", color=BLUE, ms=3.5, lw=1.4); ax[1].set_ylim(0, .1); ax[1].set_xticks([0, 2, 4, 6]); ax[1].set_xlabel("Spare misses $h_T$"); ax[1].set_ylabel("Level $a$"); ax[1].set_title("(b)", fontsize=8)
fig.tight_layout(w_pad=1.6); save(fig, "fig_boundary"); print("first possible certificate", (np.flatnonzero(B >= 0)[0] + 1), "misses allowed at 100/200/500 trips", B[99], B[199], B[499])

# 5 coverage by platform
main_, ex = main, ext
M = [("Stacking [ours inputs]", lambda p: main_[p]["B1_stacking_A1feats"]["picp"], GREY), ("RECAL", lambda p: main_[p]["RECAL"]["picp"], YELLOW), ("OQRNN (baseline)", lambda p: ex[p]["res"]["B3_online_QRNN"]["picp"], ORANGE),
     ("OQRNN + TCQR", lambda p: ex[p]["res"]["B3+TCQR"]["picp"], BLUE), ("FL-OQRNN + TCQR", lambda p: ex[p]["res"]["FL-B3+TCQR"]["picp"], GREEN)]
M[0] = ("Stacking", *M[0][1:]); fig, ax = plt.subplots(figsize=(FULL, 2.2)); x = np.arange(6)
for i, (nm, f, c) in enumerate(M): ax.bar(x + (i - 2) * .16, [f(p) for p in PL], .14, color=c, label=nm, zorder=3)
ax.axhline(.9, color=INK, lw=.9, ls="--", zorder=4); ax.set_xticks(x, [LAB[p] for p in PL]); ax.set_ylim(.3, 1); ax.set_ylabel("Coverage"); ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(.5, 1.2)); fig.tight_layout(); save(fig, "fig_types")

# 6 first trips
fig, ax = plt.subplots(figsize=(COL, 2.1)); run = lambda c: np.cumsum(np.asarray(c[:40], float)) / np.arange(1, 41)
for nm, f, c, ls in (("OQRNN + TCQR", lambda p: ex[p]["curves"]["B3+TCQR"]["cover"], BLUE, "-"), ("RECAL", lambda p: mcur[p]["curves"]["RECAL"]["cover"], YELLOW, "-."), ("ACI", lambda p: mcur[p]["curves"]["ACI"]["cover"], GREY, ":"), ("OQRNN (baseline)", lambda p: ex[p]["curves"]["B3_online_QRNN"]["cover"], ORANGE, "--")):
    ax.plot(np.arange(1, 41), np.mean([run(f(p)) for p in PL], 0), color=c, lw=1.7, ls=ls, label=nm)
ax.axhline(.9, color=INK, lw=.8, ls=(0, (1, 2))); ax.set_xlim(1, 40); ax.set_ylim(.3, 1.02); ax.set_xlabel("Trips completed on the new vehicle type"); ax.set_ylabel("Cumulative coverage"); ax.legend(ncol=2, loc="lower center"); save(fig, "fig_first_trips")

# 7 offsets of TCQR
fig, ax = plt.subplots(figsize=(COL, 2.3))
for p, c, ls in zip(PL, (BLUE, ORANGE, GREEN, YELLOW, PINK, PURPLE), ("-", "--", "-.", "-", "--", "-.")):
    r = D[p]; T = runs(r)[1]; o = T - r["o_0"][:, 2]; full = T >= K.CAP; z = np.where(full, np.nan, o)[:60]; ax.plot(np.arange(1, len(z) + 1), z, color=c, ls=ls, lw=1.4, label=LAB[p])
ax.set_xlim(1, 60); ax.set_xlabel("Trips completed"); ax.set_ylabel("Upper offset $c^+_t$ (pp)"); ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(.5, 1.25), columnspacing=1, handlelength=2.2); save(fig, "fig_offsets")

# 8 certificates
fig, ax = plt.subplots(2, 7, figsize=(FULL, 3.1), sharey=True)
def ends(r):                                                                  # order in which the trips end
    return np.argsort(r["end"], kind="stable") if "end" in r else np.arange(len(r["y"]))
import rwth_test as RT
def fleet_runs(r):
    e, k = RT.ended(r["start"], r["end"]); f = lambda m: RT.bounds(r, 0, m)[1][e]; return f("OQRNN"), f("TCQR"), f("Earned"), None
for a, (p, r) in zip([ax[0, i] for i in range(6)] + list(ax[1]), (D | {p: dict(np.load(f"{d}{p}.npz")) for p, d in NEW.items()}).items()):
    y = r["y"] if hasattr(r["y"], "ev") else r["y"][ends(r)]; R, T, E, _ = fleet_runs(r) if "end" in r else runs(r)
    for nm, h, c, ls in (("OQRNN (baseline)", R, ORANGE, ":"), ("TCQR", T, GREEN, "--"), ("Earned margin", E, BLUE, "-")):
        S_, N, cert, _ = K.monitor(y, h); U = 100 * K.upper_bound(S_, N); a.plot(np.arange(1, len(y) + 1), U, color=c, ls=ls, lw=1.5, label=nm)
    if cert.any(): k = cert.argmax(); a.plot(k + 1, U[k], "o", color=BLUE, ms=6, mec="white", mew=1.2, zorder=5)
    a.text(.97, .93, f"certified at\ntrip {cert.argmax() + 1}" if cert.any() else "not certified", transform=a.transAxes, ha="right", va="top", fontsize=7.8, bbox=dict(fc="white", ec="none", pad=1.2), zorder=6)
    a.axhline(10, color=INK, lw=.9, ls=(0, (1, 2))); a.set_ylim(0, 50); a.set_xlim(0, len(y)); a.set_title(LAB[p] if p in LAB else (TL | NEWT)[p], fontsize=8)
for a in ax[-1]: a.set_xlabel("Trips completed")
ax[0, 0].set_ylabel("Development\nupper limit $U_T$ (%)"); ax[1, 0].set_ylabel("Tests\nupper limit $U_T$ (%)")
ax[0, 6].axis("off"); ax[0, 6].legend(*ax[0, 0].get_legend_handles_labels(), loc="center", handlelength=1.5, borderpad=0, fontsize=7.4, handletextpad=.5); fig.tight_layout(w_pad=.4); save(fig, "fig_certificates")

# 9 margin at work in the final tests
fig, ax = plt.subplots(2, 4, figsize=(FULL, 2.7), sharex="col", gridspec_kw=dict(height_ratios=[1, 1.15]))
for j, p in enumerate(TEST):
    r = D[p]; y = r["y"]; R, T, E, lev = runs(r); n = 374; u = r["o_0"][:, 2]; ok = lambda h: np.where((h >= K.CAP) | (u > 100) | (u < -10), np.nan, h - u)[:n]; t = np.arange(1, n + 1); miss = np.flatnonzero(y[:n] > E[:n]) + 1
    ax[0, j].step(t, lev[:n], where="mid", color=BLUE, lw=1.1); ax[0, j].set_ylim(0, .1); ax[0, j].set_title(TL[p], fontsize=8.5)
    ax[0, j].plot(miss, np.full(len(miss), .094), "|", color=ORANGE, ms=5, mew=1)
    ax[1, j].plot(t, ok(E), color=BLUE, lw=1.1, label="Earned margin"); ax[1, j].plot(t, ok(T), color=GREEN, lw=1.1, ls="--", label="TCQR"); ax[1, j].set_xlabel("Trips completed"); ax[1, j].set_xlim(1, n)
ax[0, 0].set_ylabel("Level $a$"); ax[1, 0].set_ylabel("Margin added (pp)"); fig.legend(*ax[1, 0].get_legend_handles_labels(), loc="upper center", ncol=2, bbox_to_anchor=(.5, 1.07)); fig.tight_layout(h_pad=.4); save(fig, "fig_margin")

# 10 difference to the main baseline (same data and bootstrap as baseline_compare.py)
if "--no-bootstrap" not in sys.argv:
    import io, contextlib; buf = io.StringIO()
    with contextlib.redirect_stdout(buf): exec(open("baseline_compare.py", encoding="utf-8").read(), dict(__name__="x"))
    L = [l for l in buf.getvalue().splitlines() if " | " in l]; print("\n".join(L)); num = re.compile(r"([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]"); Z = np.array([[list(map(float, m)) for m in num.findall(l)] for l in L])
    fig, ax = plt.subplots(1, 3, figsize=(FULL, 1.55), sharey=True); nm = ["Development (6 types)", "VW ID.3", "CUPRA Born", "Renault Zoe"]  # test 3 is not part of baseline_compare.py
    for a, k, t in zip(ax, (0, 1, 3), ("Change in coverage", "Change in miss rate", "Change in unused reserve (pp)")):
        for i in range(4): e, lo, hi = Z[i, k]; a.plot([lo, hi], [3 - i] * 2, color=BLUE, lw=1.8, solid_capstyle="butt"); a.plot(e, 3 - i, "o", color=BLUE, ms=5)
        a.axvline(0, color=INK, lw=.8, ls="--"); a.set_xlabel(t); a.set_ylim(-.6, 3.6); a.grid(axis="y", visible=False)
    ax[0].set_yticks(range(4), nm[::-1]); fig.tight_layout(w_pad=1); save(fig, "fig_improvement")

# 11 safety against extra charging
P = pd.read_csv("results/pareto_L1.csv"); fig, ax = plt.subplots(figsize=(COL, 2.3))
for m, l, c, k in (("Source-only CQR", "CQR (training only)", GREY, "v"), ("Target-only recal", "RECAL", YELLOW, "^"), ("CQRmix", "CQRmix", PINK, "D"), ("TCQR", "TCQR", BLUE, "o")):
    d = P[P.method == m].sort_values("alpha"); ax.plot(100 * d.unnecessary, 100 * d.violation, "-" + k, color=c, lw=1.4, ms=3.5, label=l)
d = P[P.method == "A3 raw band"]; ax.plot(100 * d.unnecessary, 100 * d.violation, "s", color=ORANGE, ms=6, label="OQRNN (baseline)")
ax.set_xlim(11, 45); ax.set_ylim(-.03, 1.1); ax.set_xlabel("Unnecessary charging before departure (%)"); ax.set_ylabel("Reserve violations (%)"); ax.legend(loc="upper right"); save(fig, "fig_tradeoff")

# 12 other forecasters
F = pd.read_csv("results/forecasters_L1_rev.csv").groupby(["forecaster", "method"]).picp.mean(); m = lambda k: np.mean([ex[p]["res"][k]["picp"] for p in PL])
R = [("OQRNN", m("B3_online_QRNN"), m("B3+TCQR"))] + [(l, F[(k, "raw band")], F[(k, "TCQR")]) for l, k in (("LightGBM", "LightGBM-QR"), ("NGBoost", "NGBoost-Normal"))]; fig, ax = plt.subplots(figsize=(COL, 1.45))
for i, (l, a, b) in enumerate(R):
    ax.plot([a, b], [i, i], color="#cccccc", lw=2, zorder=2); ax.plot(a, i, "s", color=ORANGE, ms=6, zorder=3, label=None if i else "without calibration"); ax.plot(b, i, "o", color=BLUE, ms=6, zorder=3, label=None if i else "with TCQR"); ax.text(a - .015, i, f"{a:.3f}", ha="right", va="center", fontsize=7.5); ax.text(b + .015, i, f"{b:.3f}", va="center", fontsize=7.5)
ax.axvline(.9, color=INK, ls="--", lw=.8); ax.set_yticks(range(3), [r[0] for r in R]); ax.set_xlim(.5, 1); ax.set_ylim(-.5, 2.5); ax.grid(axis="y", visible=False); ax.set_xlabel("Coverage on unseen vehicle types"); ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(.5, 1.28)); save(fig, "fig_forecasters")

# 13 inputs behind the risk of a miss (used in the WEVJ version)
X = pd.read_csv("results/xai_risk_shap_L1.csv", index_col=0); X = X / X.sum(); X = X.loc[X.mean(axis=1).nlargest(12).index]; print((100 * X).round(0).to_string())
NM = {"dist_km": "planned distance", "plan_speed": "planned speed", "eta_min": "planned duration", "soc0": "start SOC"}
if os.environ.get("FIG_SHAP"):
    fig, ax = _sub(figsize=(4.6, 2.9)); ax.imshow(100 * X.values, cmap="Blues", vmin=0, vmax=30, aspect="auto"); ax.grid(False)
    lab = os.environ["FIG_SHAP"].split(","); assert len(lab) == 12
    for i in range(12):
        for j in range(6): v = 100 * X.values[i, j]; ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.5, color="white" if v > 17 else INK)
    ax.set_yticks(range(12), lab); ax.set_xticks(range(6), [LAB[p] for p in PL]); ax.tick_params(length=0); [q.set_visible(False) for q in ax.spines.values()]; save(fig, "fig_risk")

# 13 certified trips and miss rate against unused reserve (constant levels against the earned margin)
import csv
if os.path.exists("results/revise/curve.csv"):
    C = pd.read_csv("results/revise/curve.csv"); TC = pd.read_csv("results/tesla_test/curve.csv"); TS = pd.read_csv("results/tesla_test/summary.csv"); TS["platform"] = TC["platform"] = "Tesla_Model_3"; TE = TS[TS.method == "Earned"].rename(columns=dict(cert="cert_share")); C = pd.concat([C, TC, TE[["platform", "over", "cert_share", "miss"]]]); C["g"] = C.platform.where(C.platform.isin(TEST), "Development"); C["level"] = C.level.fillna(-1)
    A = C.groupby(["g", "level", "platform"])[["over", "cert_share", "miss"]].mean().groupby(["g", "level"]).mean(); M = pd.concat([pd.read_csv("results/revise/calib.csv"), TS]); M["g"] = M.platform.where(M.platform.isin(TEST), "Development")
    B = M.groupby(["g", "method", "platform"])[["over", "cert", "miss"]].mean().groupby(["g", "method"]).mean().rename(columns=dict(cert="cert_share"))
    XT = pd.read_csv("results/clean/methods.csv").query("kind == 'clean' and L == -10 and method == 'Extension'"); XT["g"] = XT.platform.where(XT.platform.isin(TEST), "Development"); XT = XT.groupby(["g", "platform"])[["over", "cert", "miss"]].mean().groupby("g").mean()
    fig, ax = plt.subplots(2, 5, figsize=(FULL, 3.1), sharey="row", sharex="col")
    for j, (g_, t) in enumerate([("Development", "Development (6 types)"), *TL.items()]):
        a = A.loc[g_]; c = a.drop(index=-1).loc[.01:.10]; e = a.loc[-1]
        for i, q in enumerate(("cert_share", "miss")):
            x = ax[i, j]; x.plot(c.over, c[q], "-o", color=ORANGE, ms=3, lw=1.3, label="Constant level, 0.01 to 0.10")
            for m, col, mk in (("TCQR", GREEN, "s"), ("CQRmix", PURPLE, "^"), ("PID", GREY, "D")): x.plot(B.loc[(g_, m), "over"], B.loc[(g_, m), q], mk, color=col, ms=5, label="Conformal PID" if m == "PID" else m, mec="white", mew=.6)
            x.plot(XT.loc[g_, "over"], XT.loc[g_, "cert" if i == 0 else "miss"], "P", color=YELLOW, ms=6.5, mec="white", mew=.6, label="Earned, long-trip ext.", zorder=4)
            x.plot(e.over, e[q], "*", color=BLUE, ms=11, mec="white", mew=.6, label="Earned margin", zorder=5); x.spines[["top", "right"]].set_visible(False); x.grid(alpha=.25, lw=.5)
        ax[0, j].set_title(t, fontsize=8); ax[1, j].axhline(.10, color=INK, lw=.8, ls=":"); ax[1, j].set_xlabel("Unused reserve (pp)")
    ax[0, 0].set_ylabel("Certified trips"); ax[1, 0].set_ylabel("Miss rate"); ax[0, 0].set_ylim(-.03, 1); ax[1, 0].set_ylim(0, .15); H_, L_ = ax[0, 0].get_legend_handles_labels()
    fig.legend(H_, L_, loc="upper center", ncol=6, frameon=False, bbox_to_anchor=(.5, 1.0), handletextpad=.4, columnspacing=1.1); fig.tight_layout(rect=(0, 0, 1, .94), w_pad=.8, h_pad=.6); save(fig, "fig_curve")
    # 14 coverage by trip distance
    TD = pd.read_csv("results/tesla_test/distance.csv").assign(platform="Tesla_Model_3"); TD["bin"] += " km"; X = pd.concat([pd.read_csv("results/revise/dist.csv"), TD, pd.read_csv("results/revise/dist_ext.csv")]); BN = ["0.5-5 km", "5-10 km", "10-20 km", "20-50 km", ">50 km"]; EW = two("ci"); EW["bin"] += " km"; X = pd.concat([X, EW]); fig, ax = plt.subplots(2, 4, figsize=(FULL, 3.0), sharey=True); lg = ax[1, 3]; ax = ax.ravel()
    for x, (p, t) in zip(ax, (TL | NEWT).items()):
        z = X[X.platform == p]; n = z[z.method == "Earned"].groupby("bin").n.first(); bb = [b_ for b_ in BN if n.get(b_, 0) >= 10]
        for m, col, mk, l in (("OQRNN", ORANGE, "o", "OQRNN (baseline)"), ("CQRmix", PURPLE, "^", "CQRmix"), ("Constant 0.02", YELLOW, "D", "Constant level 0.02"), ("Earned", BLUE, "s", "Earned margin"), ("Extension", GREEN, "v", "Earned, long-trip ext.")):
            v = z[z.method == m].groupby("bin").cover.mean().reindex(bb); x.plot(range(len(bb)), v, "-", marker=mk, color=col, ms=4, lw=1.3, label=l, mec="white", mew=.5)
        x.axhline(.9, color=INK, lw=.8, ls="--"); x.set_xticks(range(len(bb)), [f"{b_.replace(' km', '').replace('0.5-5', '<5').replace('-', '–')}\n({n[b_]})" for b_ in bb]); x.set_title(t, fontsize=8); x.tick_params(axis="x", labelsize=6.8); x.spines[["top", "right"]].set_visible(False); x.grid(axis="y", alpha=.25, lw=.5); x.set_xlim(-.25, len(bb) - .75)
    ax[0].set_ylabel("Coverage"); ax[4].set_ylabel("Coverage"); ax[0].set_ylim(.5, 1); [x.set_xlabel("Distance (km); (trips)") for x in ax[3:7]]; lg.axis("off"); lg.legend(*ax[0].get_legend_handles_labels(), loc="center", frameon=False); fig.tight_layout(w_pad=1, h_pad=.6); save(fig, "fig_distance")

# 15 certified trips against unused reserve on all eleven test types
if os.path.exists("results/clean/curve.csv"):
    c1 = pd.read_csv("results/clean/curve.csv").query("kind == 'clean' and L == -10"); m1 = pd.read_csv("results/clean/methods.csv").query("kind == 'clean' and L == -10").rename(columns=dict(platform="type")); c2 = pd.read_csv("results/drives_test/curve.csv"); m2 = pd.read_csv("results/drives_test/summary.csv").replace(dict(method={"Conformal PID": "PID"})); c1 = pd.concat([c1, two("curve")]); m1 = pd.concat([m1, two("summary").rename(columns=dict(platform="type"))])
    CV = pd.concat([c1.rename(columns=dict(platform="type"))[["type", "level", "over", "cert"]], c2[["type", "level", "over", "cert"]]]).groupby(["type", "level"]).mean(); MT = pd.concat([m1[["type", "method", "over", "cert"]], m2[["type", "method", "over", "cert"]]]).groupby(["type", "method"]).mean()
    fig, ax = plt.subplots(2, 6, figsize=(FULL, 3.2), sharey=True); T8 = dict(TL) | NEWT | {k: f"{k} ({n} cars)" for k, n in (("LFP01", 22), ("NMC01", 20), ("NMC02", 19), ("NMC03", 18))}
    for z, (p, t) in zip(ax.flat, T8.items()):
        c = CV.loc[p].loc[.01:.10]; z.plot(c.over, c.cert, "-o", color=ORANGE, ms=2.8, lw=1.3, label="Constant level, 0.01 to 0.10")
        for m, col, mk, l in (("TCQR", GREEN, "s", "TCQR"), ("CQRmix", PURPLE, "^", "CQRmix"), ("PID", GREY, "D", "Conformal PID")): z.plot(*MT.loc[(p, m)], mk, color=col, ms=5, mec="white", mew=.6, label=l)
        z.plot(*MT.loc[(p, "Extension")], "P", color=YELLOW, ms=6.5, mec="white", mew=.6, label="Earned, long-trip ext.", zorder=4); z.plot(*MT.loc[(p, "Earned")], "*", color=BLUE, ms=11, mec="white", mew=.6, label="Earned margin", zorder=5); z.set_title(t, fontsize=8); z.set_ylim(-.03, 1.02)
    for z in ax[1, :5]: z.set_xlabel("Unused reserve (pp)")
    ax[0, 0].set_ylabel("Certified trips"); ax[1, 0].set_ylabel("Certified trips or drives"); ax[1, 5].axis("off"); H_, L_ = ax[0, 0].get_legend_handles_labels(); L_[0] = "Constant level,\n0.01 to 0.10"; ax[1, 5].legend(H_, L_, loc="center", handletextpad=.4, borderpad=0); fig.tight_layout(w_pad=.6, h_pad=.9); save(fig, "fig_same")

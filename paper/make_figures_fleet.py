"""Figures of the article that belong to Extensions XVI, XVII and XVIII: overview, procedure, margin rule, certificates, equal reserve, trip distance, fleets.
python paper/make_figures_fleet.py --inputs=L1 [--fleets=<folder>] [--leaf=<folder>]   (the other figures: make_figures_ieee.py)"""
import sys, os, re, json; sys.path[:0] = [".", "paper"]
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
import certificate as K, earned as Q, fleet_core as F, fleet_eval as V
FD = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--fleets=")), "results/audi_fleets").rstrip("/") + "/"; LD = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--leaf=")), "results/leaf_fleets").rstrip("/") + "/"; OUT = os.environ.get("FIG_OUT", "paper/latex_ieee_ojvt/figures"); PNG = os.environ.get("FIG_PNG")
src = open("paper/make_figures.py", encoding="utf-8").read(); h = open("paper/make_figures_ieee.py", encoding="utf-8").read()
exec(src[src.index("PL = "):src.index("fig, ax = plt.subplots(figsize=(6.0, 3.55))")])
exec(h[h.index("plt.rcParams.update"):h.index('g = K.load("L1")')])
def save(f, n):
    f.savefig(f"{OUT}/{n}.pdf")
    if PNG: f.savefig(f"{PNG}/{n}.png", dpi=200)
    plt.close(f)
T7 = V.T7; NM = dict(zip(T7, ["VW ID.3", "CUPRA Born", "Renault Zoe", "Tesla Model 3", "Audi e-tron", "Smart ED", "i-MiEV/iOn"])); CO = "Constant 0.02, scaled"

# overview
b = src[src.index("fig, ax = plt.subplots(figsize=(6.0, 3.55))"):src.index("# ----", src.index("fig1_framework.png"))].replace("(6.0, 3.55)", "(FULL, 2.75)").replace('fig.savefig(f"{OUT}/fig1_framework.png"); plt.close(fig)', 'save(fig, "fig_framework")')
for o_, n_ in (("Source trips", "Training trips"), ("Source scores", "Training scores"), ('"Calibration (TCQR)", "source scores + last\\n200 target scores,\\neach tail separately"', '"Calibration", "training scores + last\\n200 new scores, scaled\\nwith the trip size"'), ("route, ETA, elevation", "route, duration, elevation"), ('"spare misses set the\\nupper-tail level\\n" r"$a$ from 0.02 to 0.08"', '"spare misses minus\\nother trips under way\\n" r"set $a$, 0.02 to 0.08"'), ("tail level", "miss level")): assert o_ in b, o_; b = b.replace(o_, n_)
def box(ax, x, y, w, h, title, text, fc, ec, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.012", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h - .022, title, ha="center", va="top", fontsize=9, fontweight="bold", color=INK); ax.text(x + w / 2, y + .022, text, ha="center", va="bottom", fontsize=8.4, color=INK, linespacing=1.2)
exec(re.sub(r"fontsize=(6\.8|7\.4)", "fontsize=8.4", b))

# procedure
LB, LO, LG, LY, GR = "#e8f1fc", "#fdeee5", "#e3f7f2", "#fdf4dc", "#f3f3f3"; N = {p: len(F.load(p)["y"]) for p in T7}; fig, ax = plt.subplots(figsize=(FULL, 1.0)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(.17, .83); fig.subplots_adjust(0, 0, 1, 1)
S = [("Development", "6 types,\n2475 trips;\none left out", LB, BLUE), ("Settings fixed", "certificate,\nmargin rule", GR, GREY), ("Test 1", "VW ID.3,\nCUPRA Born;\n1807 trips", LG, GREEN), ("Scaling fixed", "for long trips", GR, GREY), ("Tests 2 and 3", "Renault Zoe,\nTesla Model 3;\n1930 trips", LG, GREEN), ("Data corrected", "13 trips; all\nruns repeated", LY, YELLOW), ("Tests 4 and 5", f"Audi, Smart,\ni-MiEV/iOn;\n{sum(N[p] for p in T7[4:])} trips", LG, GREEN), ("Rule repaired", "trips under\nway counted", LY, YELLOW), ("Fleet tests", "Audi e-tron,\nNissan Leaf;\n2638 cars", LG, GREEN)]; W5 = .1; gap = (1 - .006 - len(S) * W5) / (len(S) - 1)
for i, (t, s, f, e) in enumerate(S):
    x_ = .003 + i * (W5 + gap); ax.add_patch(FancyBboxPatch((x_, .2), W5, .6, boxstyle="round,pad=0,rounding_size=0.01", fc=f, ec=e, lw=1.2, mutation_aspect=4)); ax.text(x_ + W5 / 2, .7, t, ha="center", va="center", fontsize=7, fontweight="bold"); ax.text(x_ + W5 / 2, .41, s, ha="center", va="center", fontsize=7.2, linespacing=1.2)
    if i: arrow(ax, (x_ - gap, .5), (x_, .5))
save(fig, "fig_protocol")

# certificate and margin rule
n = 500; H = Q.spare_table(n, jmax=60); T = np.arange(n + 1); B = H[0]; fig, ax = plt.subplots(1, 2, figsize=(COL, 1.75), gridspec_kw=dict(width_ratios=[1.45, 1]))
ax[0].step(T + 1, np.where(B >= 0, B, np.nan), where="post", color=BLUE, lw=1.6); ax[0].fill_between(T + 1, 0, np.maximum(B, 0), step="post", color=LB); ax[0].plot(T + 1, .1 * (T + 1), color=ORANGE, ls="--", lw=1.1)
ax[0].text(330, 6, "certified", fontsize=7.5); ax[0].text(210, 34, "10% of trips", fontsize=7.5, ha="right"); ax[0].set(xlim=(0, n), ylim=(0, 50), xlabel="Trips completed", ylabel="Misses"); ax[0].set_title("(a)", fontsize=8)
hh = np.arange(-1, 7); ax[1].plot(hh, .02 + .06 * np.clip(hh / 4, 0, 1), "-o", color=BLUE, ms=3.5, lw=1.4); ax[1].set(ylim=(0, .1), xlabel="$h - m$", ylabel="Level $a$"); ax[1].set_xticks([0, 2, 4, 6]); ax[1].set_title("(b)", fontsize=8); fig.tight_layout(w_pad=1.6); save(fig, "fig_boundary")

# certificates of the seven test types
fig, ax = plt.subplots(2, 4, figsize=(FULL, 2.4), sharey=True)
for a, p in zip(ax.flat, T7):
    r = F.load(p); z = F.Rec(r); lim = F.limits(len(z.y)); y = z.y[z.order]
    for nm, m, c, ls in (("OQRNN (baseline)", "OQRNN", ORANGE, ":"), ("CQRmix", "CQRmix", PURPLE, "--"), ("Earned margin", "Main", BLUE, "-")):
        hi = z.method(0, lim, m)[1][z.order]; S_, N_, cert, _ = K.monitor(y, hi); U = 100 * K.upper_bound(S_, N_); a.plot(np.arange(1, len(y) + 1), U, color=c, ls=ls, lw=1.5, label=nm)
    k = cert.argmax(); a.plot(k + 1, U[k], "o", color=BLUE, ms=6, mec="white", mew=1.2, zorder=5); a.text(.97, .93, f"certified at\ntrip {k + 1}", transform=a.transAxes, ha="right", va="top", fontsize=7.8, bbox=dict(fc="white", ec="none", pad=1.2), zorder=6)
    a.axhline(10, color=INK, lw=.9, ls=(0, (1, 2))); a.set(ylim=(0, 40), xlim=(0, len(y)), xlabel="Trips completed"); a.set_title(NM[p], fontsize=8)
for a in ax[:, 0]: a.set_ylabel("Upper limit $U_T$ (%)")
ax[1, 3].axis("off"); ax[1, 3].legend(*ax[0, 0].get_legend_handles_labels(), loc="center"); fig.tight_layout(w_pad=.4); save(fig, "fig_certificates")

# certified trips against reserve: seven types and the fleets
C = pd.read_csv("results/fleet/curve.csv").query("scaled == 1").groupby(["type", "level"])[["over", "cert"]].mean(); M = pd.read_csv("results/fleet/summary.csv").groupby(["type", "method"])[["over", "cert"]].mean(); FC, FM = (pd.read_csv(f"{FD}{n}.csv") for n in ("curve", "summary")); FC = FC.groupby(["size", "level"])[["over", "cert"]].mean(); FM = FM.groupby(["size", "method"])[["over", "cert"]].mean(); LC, LM = (pd.read_csv(f"{LD}{n}.csv").query("size == 10").groupby(k)[["over", "cert"]].mean() for n, k in (("curve", "level"), ("summary", "method")))
fig, ax = plt.subplots(2, 6, figsize=(FULL, 2.45), sharey=True); P = [(NM[p], C.loc[p], M.loc[p]) for p in T7] + [(f"Audi, {s} cars", FC.loc[s], FM.loc[s]) for s in (10, 30, 100)] + [("Leaf, 10 cars", LC, LM)]
for z, (t, c, m) in zip(ax.flat, P):
    c = c.loc[.01:.10]; z.plot(c.over, c.cert, "-o", color=ORANGE, ms=2.8, lw=1.3, label="Constant level,\n0.01 to 0.10")
    for q, col, mk, l in (("TCQR", GREEN, "s", "TCQR"), ("CQRmix", PURPLE, "^", "CQRmix")): z.plot(*m.loc[q], mk, color=col, ms=5, mec="white", mew=.6, label=l)
    z.plot(*m.loc["Main"], "*", color=BLUE, ms=11, mec="white", mew=.6, label="Earned margin", zorder=5); z.set_title(t, fontsize=8); z.set_ylim(-.03, 1.03); z.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(4))
for z in ax.flat[5:11]: z.set_xlabel("Unused reserve (pp)")
for z in ax[:, 0]: z.set_ylabel("Certified trips")
for z in ax.flat[11:]: z.axis("off")
ax[1, 5].legend(*ax[0, 0].get_legend_handles_labels(), loc="center left", handletextpad=.4, borderpad=0); fig.tight_layout(w_pad=.5, h_pad=.8); save(fig, "fig_same")

# trip distance
D = pd.read_csv("results/fleet/distance.csv"); BN = ["0.5-5", "5-10", "10-20", "20-50", ">50"]; fig, ax = plt.subplots(2, 4, figsize=(FULL, 2.2), sharey=True)
for x, p in zip(ax.flat, T7):
    z = D[D.type == p]; n_ = z[z.method == "Main"].groupby("bin").n.first(); bb = [b_ for b_ in BN if n_.get(b_, 0) >= 10]
    for m, col, mk, l in (("OQRNN", ORANGE, "o", "OQRNN (baseline)"), ("CQRmix", PURPLE, "^", "CQRmix"), ("Simple", YELLOW, "D", "Earned, not scaled"), ("Main", BLUE, "s", "Earned margin")): x.plot(range(len(bb)), 100 * z[z.method == m].groupby("bin").miss.mean().reindex(bb), "-", marker=mk, color=col, ms=4, lw=1.3, label=l, mec="white", mew=.5)
    x.axhline(10, color=INK, lw=.8, ls=(0, (1, 2))); x.set_xticks(range(len(bb)), [f"{b_.replace('0.5-5', '<5').replace('-', '–')}\n({n_[b_]})" for b_ in bb]); x.set_title(NM[p], fontsize=8); x.tick_params(axis="x", labelsize=6.8); x.grid(axis="x", visible=False); x.set_xlim(-.25, len(bb) - .75)
for x in ax.flat[4:7]: x.set_xlabel("Distance (km); (trips)")
for x in ax[:, 0]: x.set_ylabel("Misses (%)")
ax[0, 0].set_ylim(0, None); ax[1, 3].axis("off"); ax[1, 3].legend(*ax[0, 0].get_legend_handles_labels(), loc="center"); fig.tight_layout(w_pad=.8, h_pad=.6); save(fig, "fig_distance")

# fleets: one point per fleet, both models
G = pd.read_csv(f"{FD}fleets.csv").groupby(["size", "fleet"]).gain.mean(); GL = pd.read_csv(f"{LD}fleets.csv").groupby(["size", "group"]).gain.mean(); r = np.random.default_rng(3); fig, ax = plt.subplots(1, 2, figsize=(COL, 1.95)); sz = [10, 30, 100]
SA = pd.read_csv(f"{FD}summary.csv"); SL = pd.read_csv(f"{LD}summary.csv"); SL = SL.assign(fleet=SL.fleet.str.split("_").str[0]); ex = lambda d: d[d.method == "Published extension"].groupby(["size", "fleet"]).exposed.mean()
jit = lambda k: np.linspace(-.15, .15, k)[r.permutation(k)] if k > 1 else np.zeros(1)
for a, (u, w) in zip(ax, ((G, GL), (ex(SA), ex(SL)))):
    for i, s in enumerate(sz):
        for d, o_, mk, fc, l in ((u, -.2, "o", BLUE, "Audi e-tron"), (w, .2, "D", "white", "Nissan Leaf")): v = 100 * d.loc[s].to_numpy(); a.plot(i + o_ + jit(len(v)), v, mk, ms=3.2 if mk == "o" else 2.9, color=BLUE, mfc=fc, mec="white" if mk == "o" else BLUE, mew=.35 if mk == "o" else .8, label=l if i == 0 else None); a.plot([i + o_ - .17, i + o_ + .17], [v.mean()] * 2, color=INK, lw=1.3, zorder=5)
    a.set_xticks(range(3), sz); a.set_xlabel("Cars per fleet"); a.grid(axis="x", visible=False); a.set_xlim(-.5, 2.5); a.set_ylim(0, None)
ax[0].set_ylabel("Gain in certified trips (pp)"); ax[1].set_ylabel("Certified states at risk (%)"); ax[0].set_title("(a)", fontsize=8); ax[1].set_title("(b)", fontsize=8); ax[1].legend(loc="upper left", handletextpad=.2, borderpad=.1); fig.tight_layout(w_pad=1); save(fig, "fig_fleets"); print("figures written")

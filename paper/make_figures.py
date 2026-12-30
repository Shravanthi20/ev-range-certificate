"""Publication figures for the WEVJ manuscript. Run from the folder above: python paper/make_figures.py"""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = "paper/fig"
os.makedirs(OUT, exist_ok=True)
PL = ["BMW_i3", "Leaf_EV", "PHEV_1.4L", "PHEV_1.5L", "PHEV_1.8L", "PHEV_2.0L"]
LAB = {"BMW_i3": "BMW i3", "Leaf_EV": "Nissan Leaf", "PHEV_1.4L": "PHEV 1.4 L", "PHEV_1.5L": "PHEV 1.5 L",
       "PHEV_1.8L": "PHEV 1.8 L", "PHEV_2.0L": "PHEV 2.0 L"}
BLUE, ORANGE, GREEN, YELLOW, PINK, PURPLE = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2"
GREY, INK, MUTED = "#9a9a9a", "#191919", "#666666"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Palatino Linotype", "Book Antiqua", "DejaVu Serif"],
                     "font.size": 9, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.6, "axes.axisbelow": True,
                     "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight"})

main = json.load(open("results/lopo_metrics_L1.json"))
mcur = json.load(open("results/lopo_curves_L1.json"))
ext = {p: json.load(open(f"results/ext_partial_L1/{p}.json")) for p in PL}


# ---------------------------------------------------------------- Fig 1 framework
def box(ax, x, y, w, h, title, text, fc, ec, lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.015", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2, y + h - 0.022, title, ha="center", va="top", fontsize=7.4, color=INK, fontweight="bold", linespacing=1.15)
    ax.text(x + w / 2, y + 0.018, text, ha="center", va="bottom", fontsize=6.8, color=INK, linespacing=1.3)


def arrow(ax, a, b, color=MUTED, ls="-", lw=1.1):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=9, color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0))


fig, ax = plt.subplots(figsize=(6.0, 3.55))
ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off"); fig.subplots_adjust(0, 0, 1, 1)
LB, LO, LG, LY = "#e8f1fc", "#fdeee5", "#e3f7f2", "#fdf4dc"
X, W, H = [0.005, 0.262, 0.519, 0.776], 0.219, 0.225
Y1, Y2, Y3 = 0.725, 0.385, 0.03
for y, s in ((Y1, "Offline: vehicle types with data"), (Y2, "Before each trip on the new vehicle type"), (Y3, "After each trip")):
    ax.text(0.005, y + H + 0.014, s, fontsize=7.4, color=MUTED, style="italic", va="bottom")
box(ax, X[0], Y1, W, H, "Source trips", "planned route,\nBMS labels", LB, BLUE)
box(ax, X[1], Y1, W, H, "Quantile forecaster", "online QRNN,\nLightGBM or NGBoost", LB, BLUE)
box(ax, X[2], Y1, W, H, "Source scores", "out-of-fold errors\n" r"$\hat\ell-y$ and $y-\hat u$", LB, BLUE)
box(ax, X[0], Y2, W, H, "Trip inputs", "route, ETA, elevation,\nstart SOC,\ntemperature", LO, ORANGE)
box(ax, X[1], Y2, W, H, "Quantile band", r"$[\hat\ell_t,\ \hat u_t]$" "\nwith online\ncapacity estimate", LB, BLUE)
box(ax, X[2], Y2, W, H, "Calibration (TCQR)", "source scores + last\n200 target scores,\neach tail separately", LB, BLUE)
box(ax, X[3], Y2, W, H, "Bound for the driver", r"$\hat u_t$ + margin:" "\ncharge before\ndeparture or not", LY, YELLOW)
box(ax, X[3], Y3, W, H, "BMS reading", "SOC used;\nmiss if above\nthe bound", LO, ORANGE)
box(ax, X[2], Y3, W, H, "Risk certificate", r"proven limit $U_T$ on" "\naverage risk; certified\n" r"if $U_T\leq 10\%$", LG, GREEN, 2)
box(ax, X[1], Y3, W, H, "Earned margin", "spare misses set the\nupper-tail level\n" r"$a$ from 0.02 to 0.08", LG, GREEN, 2)
m1, m2, m3 = Y1 + H / 2, Y2 + H / 2, Y3 + H / 2
for i in (0, 1):
    arrow(ax, (X[i] + W, m1), (X[i + 1], m1))
for i in (0, 1, 2):
    arrow(ax, (X[i] + W, m2), (X[i + 1], m2))
arrow(ax, (X[1] + W / 2, Y1), (X[1] + W / 2, Y2 + H), BLUE); arrow(ax, (X[2] + W / 2, Y1), (X[2] + W / 2, Y2 + H), BLUE)
arrow(ax, (X[3] + W / 2, Y2), (X[3] + W / 2, Y3 + H))
arrow(ax, (X[3], m3), (X[2] + W, m3), GREEN, lw=1.8); arrow(ax, (X[2], m3), (X[1] + W, m3), GREEN, lw=1.8)
arrow(ax, (X[1] + W * 0.8, Y3 + H), (X[2] + W * 0.2, Y2), GREEN, lw=1.8)
arrow(ax, (X[3] + W * 0.2, Y3 + H), (X[2] + W * 0.8, Y2), ORANGE, ls="--")
ax.text(X[2] + W * 0.13, (Y2 + Y3 + H) / 2 - 0.012, "tail level", fontsize=6.8, color=INK, va="center")
ax.text(X[3] - 0.045, (Y2 + Y3 + H) / 2 - 0.012, "new score", fontsize=6.8, color=INK, va="center", ha="right")
fig.savefig(f"{OUT}/fig1_framework.png"); plt.close(fig)


# ---------------------------------------------------------------- Fig 2 per-platform coverage
def ext_metric(p, m, k="picp"):
    return ext[p]["res"][m][k]


meths = [("A1 stacking", lambda p: main[p]["B1_stacking_A1feats"]["picp"], GREY),
         ("RECAL", lambda p: main[p]["RECAL"]["picp"], YELLOW),
         ("A3 online QRNN", lambda p: ext_metric(p, "B3_online_QRNN"), ORANGE),
         ("A3 + TCQR (ours)", lambda p: ext_metric(p, "B3+TCQR"), BLUE),
         ("FL-A3 + TCQR (ours)", lambda p: ext_metric(p, "FL-B3+TCQR"), GREEN)]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
x = np.arange(len(PL)); w = 0.16
for i, (n, f, c) in enumerate(meths):
    ax.bar(x + (i - 2) * w, [f(p) for p in PL], w * 0.88, color=c, label=n, zorder=3)
ax.axhline(0.9, color=INK, lw=0.9, ls="--", zorder=4)
ax.text(len(PL) - 0.45, 0.905, "target 0.90", fontsize=7.5, color=INK, ha="right", va="bottom")
ax.set_xticks(x, [LAB[p] for p in PL]); ax.set_ylim(0.3, 1.0); ax.set_ylabel("Coverage of 90 % interval")
ax.legend(ncol=5, fontsize=7.3, loc="upper center", bbox_to_anchor=(0.5, 1.13))
fig.savefig(f"{OUT}/fig2_platform_coverage.png"); plt.close(fig)

# ---------------------------------------------------------------- Fig 3 cold start
N = 40


def running(cov):
    c = np.asarray(cov[:N], float)
    return np.cumsum(c) / np.arange(1, len(c) + 1)


fig, ax = plt.subplots(figsize=(7.2, 2.8))
cs = [("ACI", lambda p: mcur[p]["curves"]["ACI"]["cover"], GREY),
      ("RECAL", lambda p: mcur[p]["curves"]["RECAL"]["cover"], YELLOW),
      ("A3 online QRNN", lambda p: ext[p]["curves"]["B3_online_QRNN"]["cover"], ORANGE),
      ("A3 + TCQR (ours)", lambda p: ext[p]["curves"]["B3+TCQR"]["cover"], BLUE)]
for n, f, c in cs:
    r = np.mean([running(f(p)) for p in PL], 0)
    ax.plot(np.arange(1, N + 1), r, color=c, lw=2, label=n)
    ax.text(N + 0.6, r[-1], n.split(" [")[0].replace(" (ours)", ""), color=c, fontsize=7.5, va="center")
ax.axhline(0.9, color=INK, lw=0.9, ls="--")
ax.set_xlim(1, N + 9); ax.set_ylim(0.4, 1.02)
ax.set_xlabel("Trips completed on the new platform"); ax.set_ylabel("Cumulative coverage\n(macro over 6 platforms)")
fig.savefig(f"{OUT}/fig3_cold_start.png"); plt.close(fig)

# ---------------------------------------------------------------- Fig 4 Pareto
P = pd.read_csv("results/pareto_L1.csv")
fig, ax = plt.subplots(figsize=(5.6, 3.4))
for m, c in [("Source-only CQR", GREY), ("Target-only recal", YELLOW), ("CQRmix", PINK), ("TCQR-G", GREEN), ("TCQR", BLUE)]:
    d = P[P.method == m].sort_values("alpha")
    ax.plot(100 * d.unnecessary, 100 * d.violation, "-o", color=c, lw=2 if m == "TCQR" else 1.4, ms=4,
            label=m + (" (ours)" if m.startswith("TCQR") else ""), zorder=4 if m == "TCQR" else 3)
d = P[P.method == "A3 raw band"]
ax.plot(100 * d.unnecessary, 100 * d.violation, "s", color=ORANGE, ms=8, label="A3 raw band (fixed)", zorder=5)
ax.set_xlim(11, 45); ax.set_ylim(-0.03, 1.1)
ax.set_xlabel("Unnecessary pre-trip charging (%)"); ax.set_ylabel("Reserve violations (%)")
ax.legend(fontsize=7.5, loc="upper right")
fig.savefig(f"{OUT}/fig4_pareto.png"); plt.close(fig)

# ---------------------------------------------------------------- Fig 5 per-driver profiles (two panels, shared x)
prof = pd.DataFrame({"profile": ["Cautious\n(α = 0.04)", "Standard\n(α = 0.10)", "Relaxed\n(α = 0.20)"],
                     "target": [0.02, 0.05, 0.10], "real": [0.0161, 0.0428, 0.0939],
                     "viol": [0.05, 0.13, 0.53], "unn": [26.8, 18.8, 13.7]})
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6))
x = np.arange(3)
axs[0].bar(x - 0.18, prof.target, 0.34, color="#cfd8e3", label="target α/2", zorder=3)
axs[0].bar(x + 0.18, prof.real, 0.34, color=BLUE, label="realised (L1)", zorder=3)
axs[0].set_xticks(x, prof.profile); axs[0].set_ylabel("Upper-tail miss rate"); axs[0].legend(fontsize=7.5, loc="upper left"); axs[0].set_ylim(0, 0.12)
axs[0].set_title("(a) Each driver's own guarantee", fontsize=8.5, loc="left")
axs[1].plot(prof.unn, prof.viol, "-o", color=BLUE, lw=2, ms=6)
for i in range(3):
    axs[1].annotate(prof.profile[i].split("\n")[0], (prof.unn[i], prof.viol[i]), textcoords="offset points",
                    xytext=(6, 4), fontsize=7.5, color=INK)
axs[1].set_ylim(0, 0.62); axs[1].set_xlim(12, 30)
axs[1].set_xlabel("Unnecessary charging prompts (%)"); axs[1].set_ylabel("Reserve violations (%)")
axs[1].set_title("(b) What each profile trades", fontsize=8.5, loc="left")
fig.tight_layout(); fig.savefig(f"{OUT}/fig5_driver_profiles.png"); plt.close(fig)

# ---------------------------------------------------------------- Fig 6 forecaster families (dot plot)
F = pd.read_csv("results/forecasters_L1_rev.csv").groupby(["forecaster", "method"]).picp.mean()
a3_raw = np.mean([ext_metric(p, "B3_online_QRNN") for p in PL]); a3_t = np.mean([ext_metric(p, "B3+TCQR") for p in PL])
rows = [("A3 online QRNN", a3_raw, a3_t),
        ("LightGBM-QR", F[("LightGBM-QR", "raw band")], F[("LightGBM-QR", "TCQR")]),
        ("NGBoost", F[("NGBoost-Normal", "raw band")], F[("NGBoost-Normal", "TCQR")])]
fig, ax = plt.subplots(figsize=(5.6, 2.2))
for i, (n, r, t) in enumerate(rows):
    ax.plot([r, t], [i, i], color="#cccccc", lw=2, zorder=2)
    ax.plot(r, i, "o", color=ORANGE, ms=8, zorder=3, label="raw quantile band" if i == 0 else None)
    ax.plot(t, i, "o", color=BLUE, ms=8, zorder=3, label="+ TCQR" if i == 0 else None)
    ax.text(r - 0.012, i, f"{r:.2f}", ha="right", va="center", fontsize=7.5, color=MUTED)
    ax.text(t + 0.012, i, f"{t:.2f}", ha="left", va="center", fontsize=7.5, color=MUTED)
ax.axvline(0.9, color=INK, ls="--", lw=0.9)
ax.set_yticks(range(3), [r[0] for r in rows]); ax.set_xlim(0.5, 1.0); ax.set_ylim(-0.6, 2.6)
ax.set_xlabel("Coverage on unseen platforms (macro, L1)"); ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2)
ax.grid(axis="y", visible=False)
fig.savefig(f"{OUT}/fig6_forecasters.png"); plt.close(fig)
print("figures written to", OUT)

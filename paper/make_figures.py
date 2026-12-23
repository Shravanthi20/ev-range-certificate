"""Publication figures for the WEVJ manuscript. Run from soc_study/: python paper/make_figures.py"""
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
def box(ax, x, y, w, h, text, fc, ec, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02", fc=fc, ec=ec, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.3, color=INK,
            fontweight="bold" if bold else "normal", linespacing=1.35)


def arrow(ax, a, b, color=MUTED, style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle=style, mutation_scale=11, color=color, lw=1.1, linestyle=ls))


fig, ax = plt.subplots(figsize=(8.4, 4.2))
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.03, 1.0); ax.axis("off")
LB, LO, LG, LY = "#e8f1fc", "#fdeee5", "#e3f7f2", "#fdf4dc"
ax.text(0.01, 0.97, "Offline (source platforms)", fontsize=8, color=MUTED, style="italic", va="top")
ax.text(0.01, 0.50, "Online (unseen target platform, trip by trip)", fontsize=8, color=MUTED, style="italic", va="top")
box(ax, 0.01, 0.62, 0.20, 0.26, "5 source platforms\n(trips, route-planner\ninputs, BMS labels)", LB, BLUE)
box(ax, 0.27, 0.62, 0.21, 0.26, "Quantile forecaster\n(A3 QRNN, LightGBM-QR\nor NGBoost;\ncentral or FedAvg)", LB, BLUE)
box(ax, 0.54, 0.62, 0.20, 0.26, r"Out-of-fold" "\n" r"source scores" "\n" r"$e^-=\hat\ell-y,\ e^+=y-\hat u$" "\n" r"(mass $m_0=20$)", LB, BLUE)
arrow(ax, (0.21, 0.75), (0.27, 0.75)); arrow(ax, (0.48, 0.75), (0.54, 0.75))
box(ax, 0.01, 0.10, 0.18, 0.30, "Pre-trip inputs\n(planned route, ETA,\nelevation, start SOC,\noutside temperature)", LO, ORANGE)
box(ax, 0.24, 0.10, 0.17, 0.30, r"Quantile band" "\n" r"$[\hat\ell_t,\ \hat u_t]$" "\n" r"+ online capacity" "\n" r"estimate", LB, BLUE)
box(ax, 0.46, 0.06, 0.28, 0.38, "", LG, GREEN)
ax.text(0.60, 0.405, "TCQR calibration layer", ha="center", fontsize=8.4, fontweight="bold", color=INK)
ax.text(0.60, 0.245, "weighted quantile of source scores\n+ last W = 200 target scores,\nseparately per tail;\nACI level update per tail (γ = 0.01)\nvariants: shortfall risk control,\nper-driver α",
        ha="center", va="center", fontsize=7.0, color=INK, linespacing=1.35)
box(ax, 0.79, 0.24, 0.20, 0.20, r"Interval" "\n" r"$[\hat\ell_t-c^-_t,\ \hat u_t+c^+_t]$" "\n" r"charge-before-" "\n" r"departure decision", LY, YELLOW)
box(ax, 0.79, 0.01, 0.20, 0.15, "BMS after trip:\nΔSOC, pack energy\n(adds a new score)", LO, ORANGE)
arrow(ax, (0.19, 0.25), (0.24, 0.25)); arrow(ax, (0.41, 0.25), (0.46, 0.25)); arrow(ax, (0.74, 0.34), (0.79, 0.34))
arrow(ax, (0.79, 0.085), (0.74, 0.085), color=ORANGE, ls="--")
arrow(ax, (0.64, 0.62), (0.64, 0.44), color=BLUE)
arrow(ax, (0.375, 0.62), (0.325, 0.40), color=BLUE)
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
F = pd.read_csv("results/forecasters_L1.csv").groupby(["forecaster", "method"]).picp.mean()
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

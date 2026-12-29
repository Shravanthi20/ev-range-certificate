"""Result figures of the article drawn from the saved tables: reserve saved, misses after the first certificate, other risk limits and errors of the planned route.
python paper/make_figures_results.py   (folder of the figures in FIG_OUT, of the tables in RESULTS)"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT, R, PNG = os.environ.get("FIG_OUT", "../latex/figures"), os.environ.get("RESULTS", "results"), os.environ.get("FIG_PNG")
BLUE, ORANGE, PURPLE, INK, GREY = "#257de0", "#f47230", "#6a4ce2", "#191919", "#8a8a8a"; COL = 3.45
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5, "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": .02,
                     "axes.edgecolor": "#bbbbbb", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": .6, "axes.axisbelow": True, "legend.frameon": False, "xtick.color": INK, "ytick.color": INK})
T = [("VW_ID3", "VW ID.3"), ("CUPRA_Born", "CUPRA Born"), ("Renault_Zoe", "Renault Zoe"), ("Tesla_Model_3", "Tesla Model 3"), ("Audi_e-tron", "Audi e-tron"), ("Smart_ED", "Smart ED"), ("iMiEV_iOn", "i-MiEV/iOn")]


def save(f, n):
    f.savefig(f"{OUT}/{n}.pdf")
    if PNG: f.savefig(f"{PNG}/{n}.png", dpi=220)
    plt.close(f)


# reserve saved for the same share of certified trips, with 95 % intervals
S = pd.read_csv(f"{R}/after/same_proof.csv"); g = pd.read_csv(f"{R}/robust/groups.csv"); g = g[(g.group == "five independent") & (g.measure == "reserve saved at equal certified trips")].iloc[0]
one = lambda d, k: S[(S.data == d) & ((S.unit == k) if d == "types" else (S["size"] == k))].iloc[0][["saved", "lo", "hi"]].astype(float).to_numpy()
rows = [("Used to choose the scaling", None, 0)] + [(l, one("types", p), 0) for p, l in T[:2]] + [("Not used to choose any setting", None, 0)] + [(l, one("types", p), 1) for p, l in T[2:]] + [("Mean of these five", np.array([g["mean"], g.lo, g.hi], float), 2), ("Fleets, planned beforehand", None, 0)] + [(f"{'Audi' if d == 'audi' else 'Leaf'}, {k} cars", one(d, k), 1) for d, k in (("audi", 10), ("audi", 30), ("audi", 100), ("leaf", 10), ("leaf", 30))]
fig, ax = plt.subplots(figsize=(COL, 2.75)); n = len(rows)
for i, (l, v, kind) in enumerate(rows):
    y = n - 1 - i
    if v is None: ax.text(-.01, y, l, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, style="italic", color=INK); continue
    v = 100 * v; ax.plot(v[1:], [y, y], color=BLUE, lw=1.6, solid_capstyle="butt"); ax.plot(v[0], y, "D" if kind == 2 else "o", color=BLUE, mfc=BLUE if kind else "white", ms=5.5 if kind == 2 else 4.8, mew=1.1); ax.text(-.01, y, l, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, fontweight="bold" if kind == 2 else "normal", color=INK); ax.text(1.0, y, f"{v[0]:.0f}%", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, color=INK)
ax.axvline(0, color=INK, lw=.8); ax.set_yticks([]); ax.set_ylim(-.7, n - .4); ax.set_xlim(-3, 36); ax.set_xticks([0, 10, 20, 30]); ax.grid(axis="y", visible=False); ax.set_xlabel("Reserve saved against a constant margin (%)"); save(fig, "fig_saved")

# miss rate on the trips after the first certificate
A = pd.read_csv(f"{R}/after/intervals.csv"); B = pd.read_csv(f"{R}/after/runs.csv"); L = [("types", 0, p, l) for p, l in T] + [("audi", 30, None, "Audi, 30 cars"), ("leaf", 10, None, "Leaf, 10 cars")]
def later(d, s, p, m): a = A[(A.data == d) & (A["size"] == s) & (A.method == m) & ((A.unit == p) if p else True)]; assert len(a) == 1, (d, s, p, m, len(a)); return 100 * float(a.miss.iloc[0])
fig, ax = plt.subplots(figsize=(COL, 2.05)); y = np.arange(len(L))[::-1]
for m, l, c, k in (("Constant 0.02, scaled", "Constant level 0.02", ORANGE, "s"), ("CQRmix", "CQRmix", PURPLE, "^"), ("Main", "Earned margin", BLUE, "o")): ax.plot([later(*q[:3], m) for q in L], y, k, color=c, ms=5, mec="white", mew=.6, label=l, zorder=3)
top = max(100 * B[B.method == "Main"].later_miss); ax.axvline(10, color=INK, lw=.9, ls=(0, (3, 2))); ax.text(9.85, len(L) - .45, "limit", ha="right", va="center", fontsize=7.5); ax.set_yticks(y, [q[3] for q in L]); ax.set_xlim(0, 11); ax.set_ylim(-.6, len(L) - .1); ax.set_xlabel("Missed trips after the first certificate (%)"); ax.legend(loc="upper center", bbox_to_anchor=(.42, 1.17), ncol=3, handletextpad=.1, columnspacing=1); save(fig, "fig_after"); print("highest single run of the earned margin", round(top, 2))

# other risk limits and errors of the planned route
Q = pd.read_csv(f"{R}/robust/limits.csv"); Q = Q[Q.form == "levels in proportion"].groupby(["data", "tau"])["first"].median(); W = pd.read_csv(f"{R}/robust/route.csv"); W = W[W.method == "Main"]; M = W.groupby(["case", "type"]).mean(numeric_only=True).groupby("case").mean()
fig, ax = plt.subplots(1, 2, figsize=(COL, 2.25), gridspec_kw=dict(width_ratios=[1.1, 1]))
for d, l, k, ls in (("audi", "Audi, 30 cars", "o", "-"), ("types", "Seven types", "s", "--"), ("leaf", "Leaf, 10 cars", "D", ":")): v = [Q[(d, t)] for t in (.05, .10, .15)]; ax[0].plot([5, 10, 15], v, ls, marker=k, color=BLUE, ms=4.2, lw=1.4, mec="white", mew=.5, label=l)
ax[0].legend(loc="upper right", bbox_to_anchor=(1.08, 1.04), handlelength=1.9, handletextpad=.4, borderpad=0)
ax[0].set(xlim=(3.5, 16.5), ylim=(0, 300), xlabel="Risk limit (%)\n(a)", ylabel="Median first certificate (trip)"); ax[0].set_xticks([5, 10, 15])
C = [("main", "as in the tests"), ("random, large", "random, large"), ("random, very large", "random, very large"), ("always 10 % short", "always 10% short"), ("always 20 % short", "always 20% short"), ("always 20 % long", "always 20% long"), ("duration 30 % short", "time 30% short"), ("20 % short from the middle on", "short in 2nd half"), ("detour on 10 % of trips", "detour, 10% of trips"), ("detour on 20 % of trips", "detour, 20% of trips"), ("planner", "route planner")]; y = np.arange(len(C))[::-1]; Y = pd.read_csv(f"{R}/route/seven.csv"); Y = Y[Y.method == "Main"].groupby("type")[["miss", "miss_over1.5"]].mean().mean(); M.loc["planner", ["miss", "miss_off"]] = Y.to_numpy()
ax[1].plot([100 * M.miss[c] for c, _ in C], y, "o", color=BLUE, ms=4.6, mec="white", mew=.5, zorder=3); off = [(100 * M.miss_off[c], y[i]) for i, (c, _) in enumerate(C) if c.startswith("detour") or c == "planner"]; ax[1].plot(*zip(*off), "o", color=BLUE, mfc="white", ms=4.6, mew=1.1, zorder=3); ax[1].annotate("detour trips\nonly", off[0], xytext=(-2, 7), textcoords="offset points", ha="center", va="bottom", fontsize=7, color=INK, linespacing=.95)
ax[1].axvline(10, color=INK, lw=.9, ls=(0, (3, 2))); ax[1].set_yticks(y, [l for _, l in C]); ax[1].tick_params(axis="y", labelsize=7); ax[1].set(xlim=(0, 44), ylim=(-.6, len(C) - .4), xlabel="Missed trips (%)\n(b)"); ax[1].set_xticks([0, 10, 20, 30, 40]); ax[1].grid(axis="y", visible=False); fig.tight_layout(w_pad=.6); save(fig, "fig_robust")

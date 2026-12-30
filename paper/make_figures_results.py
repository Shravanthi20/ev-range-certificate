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
rows = [("Used to choose the scaling", None, 0)] + [(l, one("types", p), 0) for p, l in T[:2]] + [("Held out from tuning", None, 0)] + [(l, one("types", p), 1) for p, l in T[2:]] + [("Mean of these five", np.array([g["mean"], g.lo, g.hi], float), 2), ("Fleets, planned beforehand", None, 0)] + [(f"{'Audi' if d == 'audi' else 'Leaf'}, {k} cars", one(d, k), 1) for d, k in (("audi", 10), ("audi", 30), ("audi", 100), ("leaf", 10), ("leaf", 30))]
fig, ax = plt.subplots(figsize=(COL, 2.35)); n = len(rows)
for i, (l, v, kind) in enumerate(rows):
    y = n - 1 - i
    if v is None: ax.text(-.01, y, l, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, style="italic", color=INK); continue
    v = 100 * v; ax.plot(v[1:], [y, y], color=BLUE, lw=1.6, solid_capstyle="butt"); ax.plot(v[0], y, "D" if kind == 2 else "o", color=BLUE, mfc=BLUE if kind else "white", ms=5.5 if kind == 2 else 4.8, mew=1.1); ax.text(-.01, y, l, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, fontweight="bold" if kind == 2 else "normal", color=INK); ax.text(1.0, y, f"{v[0]:.0f}%", transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=7.5, color=INK)
ax.axvline(0, color=INK, lw=.8); ax.set_yticks([]); ax.set_ylim(-.7, n - .4); ax.set_xlim(-3, 36); ax.set_xticks([0, 10, 20, 30]); ax.grid(axis="y", visible=False); ax.set_xlabel("Reserve saved against a fixed level (%)"); save(fig, "fig_saved")

# miss rate on the trips after the first certificate
A = pd.read_csv(f"{R}/after/intervals.csv"); B = pd.read_csv(f"{R}/after/runs.csv"); L = [("types", 0, p, l) for p, l in T] + [("audi", 30, None, "Audi, 30 cars"), ("leaf", 10, None, "Leaf, 10 cars")]
def later(d, s, p, m): a = A[(A.data == d) & (A["size"] == s) & (A.method == m) & ((A.unit == p) if p else True)]; assert len(a) == 1, (d, s, p, m, len(a)); return 100 * float(a.miss.iloc[0])
fig, ax = plt.subplots(figsize=(COL, 1.95)); y = np.arange(len(L))[::-1]
for m, l, c, k in (("Constant 0.02, scaled", "Fixed level 0.02", ORANGE, "s"), ("CQRmix", "CQRmix", PURPLE, "^"), ("Main", "Earned margin", BLUE, "o")): ax.plot([later(*q[:3], m) for q in L], y, k, color=c, ms=5, mec="white", mew=.6, label=l, zorder=3)
top = max(100 * B[B.method == "Main"].later_miss); ax.axvline(10, color=INK, lw=.9, ls=(0, (3, 2))); ax.text(9.85, len(L) - .45, "limit", ha="right", va="center", fontsize=7.5); ax.set_yticks(y, [q[3] for q in L]); ax.set_xlim(0, 11); ax.set_ylim(-.6, len(L) - .1); ax.set_xlabel("Missed trips after the first certificate (%)"); ax.legend(loc="upper center", bbox_to_anchor=(.42, 1.17), ncol=3, handletextpad=.1, columnspacing=1); save(fig, "fig_after"); print("highest single run of the earned margin", round(top, 2))

# errors of the planned route
W = pd.read_csv(f"{R}/robust/route.csv"); W = W[W.method == "Main"]; M = W.groupby(["case", "type"]).mean(numeric_only=True).groupby("case").mean()
C = [("main", "as in the tests"), ("random, large", "random, large"), ("random, very large", "random, very large"), ("always 10 % short", "always 10% short"), ("always 20 % short", "always 20% short"), ("always 20 % long", "always 20% long"), ("duration 30 % short", "duration 30% short"), ("20 % short from the middle on", "20% short in second half"), ("detour on 10 % of trips", "detour on 10% of trips"), ("detour on 20 % of trips", "detour on 20% of trips"), ("planner", "errors of a route planner")]; y = np.arange(len(C))[::-1]; Y = pd.read_csv(f"{R}/route/seven.csv"); Y = Y[Y.method == "Main"].groupby("type")[["miss", "miss_over1.5"]].mean().mean(); M.loc["planner", ["miss", "miss_off"]] = Y.to_numpy()
fig, ax = plt.subplots(figsize=(COL, 1.95)); ax.plot([100 * M.miss[c] for c, _ in C], y, "o", color=BLUE, ms=4.8, mec="white", mew=.5, zorder=3, label="all trips"); off = [(100 * M.miss_off[c], y[i]) for i, (c, _) in enumerate(C) if c.startswith("detour") or c == "planner"]; ax.plot(*zip(*off), "D", color=BLUE, mfc="white", ms=4.4, mew=1.1, zorder=3, label="detour trips only")
ax.axvline(10, color=INK, lw=.9, ls=(0, (3, 2))); ax.text(10.6, len(C) - .75, "limit", ha="left", va="center", fontsize=7.5); ax.set_yticks(y, [l for _, l in C]); ax.set(xlim=(0, 44), ylim=(-.6, len(C) - .3), xlabel="Missed trips (%)"); ax.set_xticks([0, 10, 20, 30, 40]); ax.grid(axis="y", visible=False); ax.legend(loc="center right", handletextpad=.2, borderpad=.1); save(fig, "fig_robust")

# selection of the Audi trips
L = pd.read_csv(f"{R}/review5/left_out.csv").set_index("group").trips; n = lambda k: f"{int(L[k]):,}".replace(",", " ") if L[k] >= 1e4 else str(int(L[k])); fresh = int(L["all"] - L["departure not recorded"] - L["faster than 130 km/h"]); assert fresh - L["rise of the SOC"] == L["kept"]
S = [("10 534 347 messages of 3082 cars", "790 001 repeated messages"), ("9 744 346 messages", None), (f"{n('all')} trips", f"{n('departure not recorded')} trips below 10 km/h:\ntime of departure not recorded;\n32 trips above 130 km/h"), (f"{fresh:,}".replace(",", " ") + f" trips with a known departure\nand at most 130 km/h", f"{n('rise of the SOC')} trips in which the\nSOC rises by 2 pp or more"), (f"{n('kept')} trips", "outside 6 January to 5 July 2020, cars not in\nuse before, 108 cars not drawn, and trips after\nthe first 2000 of a fleet"), ("164 863 trips of 2433 cars\nin 100 fleets", None)]
fig, ax = plt.subplots(figsize=(5.2, 3.7)); ax.axis("off"); ax.set_xlim(0, 1); ax.set_ylim(0, len(S)); from matplotlib.patches import FancyBboxPatch  # noqa: E702
for i, (a, b) in enumerate(S):
    y0 = len(S) - 1 - i; ax.add_patch(FancyBboxPatch((.01, y0 + .2), .43, .62, boxstyle="round,pad=0,rounding_size=0.02", fc="#e8f1fc", ec=BLUE, lw=1.1, mutation_aspect=6)); ax.text(.225, y0 + .51, a, ha="center", va="center", fontsize=8, linespacing=1.15)
    if i + 1 < len(S): ax.annotate("", (.225, y0 - .18), (.225, y0 + .2), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1, shrinkA=0, shrinkB=0))
    if b: ax.annotate("", (.53, y0 + .01), (.225, y0 + .01), arrowprops=dict(arrowstyle="-|>", color=GREY, lw=.9, shrinkA=0, shrinkB=0)); ax.text(.54, y0 + .01, b, ha="left", va="center", fontsize=7.8, linespacing=1.15)
save(fig, "fig_selection")

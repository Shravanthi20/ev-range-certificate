"""Fig 9 (certificates on all platforms) and paired bootstrap for E30/E31. Run from soc_study/."""
import os, sys; sys.path.insert(0, ".")
for d in ("paper/fig", "paper/latex_wevj/figures"): os.makedirs(d, exist_ok=True)
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import certificate as K, earned as Q, earned_eval as V
src = open("paper/make_figures.py", encoding="utf-8").read()
exec(src[src.index("OUT = "):src.index("main = json")].replace("os.makedirs(OUT, exist_ok=True)", ""))
g = K.load("L1"); D = {p: (LAB[p], g["RAW"][p]) for p in PL}
D |= {p: (n, dict(np.load(f"results/final_test/{p}.npz"))) for p, n in (("VW_ID3", "VW ID.3 (final test 1)"), ("CUPRA_Born", "CUPRA Born (final test 1)"))}
D["Renault_Zoe"] = ("Renault Zoe (final test 2)", (lambda r: r | dict(veh=np.full(len(r["y"]), "ZOE1")))(dict(np.load("results/zoe_test/Renault_Zoe.npz"))))
fig, ax = plt.subplots(3, 3, figsize=(8.4, 6.2), sharey=True); rng = np.random.default_rng(0); boot = {}
for a, (p, (lab, r)) in zip(ax.flat, D.items()):
    y = r["y"]; H = Q.spare_table(len(y)); dif = []
    for sd in range(3):
        o = r[f"o_{sd}"]; T = g["calib"](o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])[1]; E = Q.earned(o[:, 2], y, r["src_hi"], H, **V.SET)[0]
        dif.append(np.c_[np.maximum(E - y, 0) - np.maximum(T - y, 0), (y > E) * 1. - (y > T)])
        if sd == 0:
            for n, h, c, ls in (("A3 raw band", np.clip(o[:, 2], -10, 100), ORANGE, ":"), ("TCQR", T, GREEN, "--"), ("Earned margin", E, BLUE, "-")):
                S, N, cert, _ = K.monitor(y, h); U = 100 * K.upper_bound(S, N); a.plot(np.arange(1, len(y) + 1), U, color=c, ls=ls, lw=1.7, label=n)
                if n == "Earned margin":
                    k = cert.argmax(); t = f"proven at trip {k + 1}" if cert.any() else "not proven"
                    if cert.any(): a.plot(k + 1, U[k], "o", color=c, ms=7, mec="white", mew=1.4, zorder=5)
                    a.text(.97, .93, t, transform=a.transAxes, ha="right", va="top", fontsize=8, color=INK, bbox=dict(fc="white", ec="none", pad=1.5), zorder=6)
    d = np.mean(dif, 0); w = pd.Series(r["veh"].astype(str)) + "_" + (pd.Series(np.arange(len(y))) // 1).astype(str)
    if "t" in r: tt = pd.to_datetime(pd.Series(r["t"])); w = pd.Series(r["veh"].astype(str)) + tt.dt.strftime("_%G_%V")
    else: w = pd.Series(g["EXT"][p]["meta"]["block"])
    c = w.factorize()[0]; nb = c.max() + 1; s = np.stack([np.bincount(c, d[:, j], nb) for j in range(2)], 1); m = np.bincount(c, minlength=nb)
    ix = rng.integers(0, nb, (2000, nb)); boot[p] = (d.mean(0), s[ix].sum(1) / m[ix].sum(1)[:, None])
    a.axhline(10, color=INK, lw=.9, ls=(0, (1, 2))); a.set_ylim(0, 50); a.set_xlim(0, len(y)); a.set_title(lab, fontsize=9, color=INK)
for a in ax[-1]: a.set_xlabel("Trips completed")
for a in ax[:, 0]: a.set_ylabel("Proven upper limit\non average risk (%)")
h, l = ax[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="upper center", ncol=3, bbox_to_anchor=(.5, 1.035)); fig.tight_layout(); fig.savefig(f"{OUT}/fig9_certificate.png")
from PIL import Image

Image.open(f"{OUT}/fig9_certificate.png").convert("RGB").save("paper/latex_wevj/figures/fig9_certificate.png", optimize=True)
for nm, P in (("old six", PL), ("new two", ["VW_ID3", "CUPRA_Born"]), ("ID3", ["VW_ID3"]), ("CUPRA", ["CUPRA_Born"]), ("Zoe", ["Renault_Zoe"])):
    e = np.mean([boot[p][0] for p in P], 0); b = np.mean([boot[p][1] for p in P], 0); print(nm, "over, miss diff", e.round(3), "CI", np.quantile(b, [.025, .975], 0).round(3).T.tolist())

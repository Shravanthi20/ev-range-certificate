"""E30 tables from the saved run. python final_report.py [--smoke]"""
import sys, glob, os
import numpy as np, pandas as pd
import certificate as K, earned as Q, earned_eval as V
d0 = "results/smoke_test" if "--smoke" in sys.argv else "results/final_test"
g = K.load("L1"); rows, veh, keep = [], [], {}
for f in sorted(glob.glob(d0 + "/*.npz")):
    p = os.path.basename(f)[:-4]; r = dict(np.load(f)); y = r["y"]; H = Q.spare_table(len(y)); sl, sh = r["src_lo"], r["src_hi"]
    for sd in range(3):
        o = r[f"o_{sd}"]; C = lambda **k: g["calib"](o[:, 0], o[:, 2], y, sl, sh, **k); T = C()
        X = {"A3 raw": (np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100)), "RECAL": C(m0=0, aci=False), "ACI": C(m0=0, sym=True), "CQRmix": C(sym=True),
             "PID": g["pid"](r, sd, y, 0.1, False), "TCQR": T, "Fixed 0.02": (T[0], Q.earned(o[:, 2], y, sh, fixed=.02)[0]),
             "Earned": (T[0], Q.earned(o[:, 2], y, sh, H, **V.SET)[0]), "anytimeCP": (T[0], V.fang(o[:, 2], y, sh, "mixture"))}
        for m, (lo, hi) in X.items():
            c = (y >= lo) & (y <= hi); L = r["km"] > 20; w = hi - lo; keep[f"{p}|{m}|{sd}"] = np.c_[lo, hi]
            wk = w + 20 * ((lo - y) * (y < lo) + (y - hi) * (y > hi))
            rows.append(dict(platform=p, seed=sd, method=m, mae=np.abs(y - o[:, 1]).mean(), cover=c.mean(), first20=c[:20].mean(), width=w.mean(), wink=wk.mean(), cover_long=c[L].mean(), miss_long=(y > hi)[L].mean(), U=K.summary(y, lo, hi)["U_end"], **Q.stats(y, hi)))
            if m in ("A3 raw", "TCQR", "Earned"):
                for v in np.unique(r["veh"]):
                    k = r["veh"] == v
                    if k.sum() >= 44: veh.append(dict(platform=p, vehicle=v, seed=sd, method=m, n=k.sum(), cover=c[k].mean(), **{a: b for a, b in K.summary(y[k], lo[k], hi[k]).items() if a in ("first", "alarm", "miss", "U_end")}))
d, v = pd.DataFrame(rows), pd.DataFrame(veh); d.to_csv(d0 + "/summary.csv", index=False); v.to_csv(d0 + "/vehicles.csv", index=False); np.savez_compressed(d0 + "/bands.npy.npz", **keep) if False else None
a = d.groupby(["platform", "method"]).mean(numeric_only=True).drop(columns="seed"); a["firsts"] = d.groupby(["platform", "method"])["first"].apply(lambda x: "/".join("-" if np.isinf(i) else str(int(i)) for i in x))
pd.set_option("display.width", 300); print(a.round(3).to_string())
if len(v): print(v.groupby(["platform", "vehicle", "method"]).agg(n=("n", "first"), cover=("cover", "mean"), miss=("miss", "mean"), U=("U_end", "mean"), cert=("first", lambda x: "/".join("-" if np.isinf(i) else str(int(i)) for i in x))).round(3).to_string())

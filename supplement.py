"""Smaller analyses of the paper that have no script of their own: tree and boosting forecasters with certificates, engine
limits of 5 % and 10 %, federated decision measures, earned margin against TCQR with intervals, nine test cars, settings
chosen without the tested type. No new forecasts. python supplement.py"""
import sys, os, json, itertools; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, certificate as K, earned as Q, experiment as E, events
from earned_eval import SET
DEV = ["PHEV_2.0L", "PHEV_1.4L", "Leaf_EV", "PHEV_1.5L", "PHEV_1.8L", "BMW_i3"]; g = K.load("L1"); C = lambda x: np.clip(x, -10, 100)


def row(y, lo, hi):
    e = y - hi; c = (y >= lo) & (y <= hi); w = hi - lo
    return dict(cover=c.mean(), first20=c[:20].mean(), miss=(e > 0).mean(), severe=(e > 5).mean(), shortfall=np.maximum(e, 0).mean(), over=np.maximum(-e, 0).mean(), width=w.mean(), winkler=(w + 20 * np.maximum(lo - y, 0) + 20 * np.maximum(e, 0)).mean(), full20=(hi >= K.CAP)[:20].sum(), nobound=(hi >= K.CAP).mean())


def macro(rows, by): d = pd.DataFrame(rows); a = d.groupby([by, "platform"]).mean(numeric_only=True); m = a.groupby(by).mean(); m["worst"] = a.cover.groupby(by).min(); m["full20"] = a.full20.groupby(by).sum(); return m.drop(columns="seed", errors="ignore").round(4)


R = []
for p in DEV:
    r = g["RAW"][p]; y = r["y"]
    for s in range(3):
        o, f = r[f"o_{s}"], r[f"of_{s}"]; b = dict(platform=p, seed=s); R += [b | dict(m="OQRNN", **row(y, C(o[:, 0]), C(o[:, 2]))), b | dict(m="FL", **row(y, C(f[:, 0]), C(f[:, 2])))]
        lo, hi = g["calib"](o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"]); R.append(b | dict(m="TCQR", **row(y, lo, hi)))
        lo, hi = g["calib"](f[:, 0], f[:, 2], y, r[f"fl_src_lo_{s}"], r[f"fl_src_hi_{s}"]); R.append(b | dict(m="FL+TCQR", **row(y, lo, hi)))
print("FEDERATED\n", macro(R, "m").to_string())

R = []
for e in ("05", "10"):
    for p in DEV:
        r = np.load(f"results/rev_eng{e}/ext_partial_L1/{p}_raw.npz", allow_pickle=True); y = events.Stream(r["y"], r["order"], r["ended"])
        for s in range(3): o = r[f"o_{s}"]; R.append(dict(eng=e, platform=p, seed=s, **row(y, *g["calib"](o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"]))))
print("ENGINE LIMIT, TCQR\n", macro(R, "eng").to_string())

for F in ("LightGBM-QR", "NGBoost-Normal"):
    n = {}
    for p in DEV:
        z = dict(np.load(f"results/families_L1_{F}_{p}.npz", allow_pickle=True)); z["y"] = events.Stream(z["y"], z["order"], z["ended"])
        c = lambda a, b: round(float(((z["y"] >= a) & (z["y"] <= b)).mean()), 3); n[p] = (c(z["lo"], z["hi"]), K.summary(z["y"], z["lo"], z["hi"])["first"], c(z["raw_lo"], z["raw_hi"]))
    print(F, "TCQR coverage, first certificate, raw coverage", n, "certified types", sum(np.isfinite(v[1]) for v in n.values()), "means", np.mean([v[0] for v in n.values()]).round(3), np.mean([v[2] for v in n.values()]).round(3))


def diff(p):                                                                  # earned - TCQR per trip, seed mean; vehicle-week blocks
    if p in DEV: r = g["RAW"][p]; t = E.T[E.T.platform == p].sort_values("start_time").start_time.to_numpy(); assert len(t) == len(r["y"])
    else: r = dict(np.load(f"results/final_test/{p}.npz")); t = r["t"]
    y = r["y"]; H = Q.spare_table(len(y)); D = 0
    for s in range(3):
        o = r[f"o_{s}"]; a = Q.earned(o[:, 2], y, r["src_hi"], H, **SET)[0]; b = g["calib"](o[:, 0], o[:, 2], y, r["src_lo"], r["src_hi"])[1]; f = lambda h: np.c_[np.maximum(h - y, 0), y > h]; D = D + (f(a) - f(b)) / 3
    u, i = np.unique(np.asarray(r["veh"]).astype(str) + pd.to_datetime(pd.Series(t)).dt.strftime("_%G%V").to_numpy(), return_inverse=True); return np.stack([np.bincount(i, D[:, j]) for j in (0, 1)], 1), np.bincount(i)


def boot(L, pooled=False):
    q = np.random.default_rng(0); B = []
    if pooled: L = [(np.concatenate([a for a, _ in L]), np.concatenate([b for _, b in L]))]
    for _ in range(2000): B.append(np.mean([s[k].sum(0) / c[k].sum() for s, c in L for k in [q.integers(0, len(c), len(c))]], 0))
    return np.mean([s.sum(0) / c.sum() for s, c in L], 0).round(3), np.percentile(B, [2.5, 97.5], 0).T.round(3).tolist()


X = {p: diff(p) for p in DEV + ["VW_ID3", "CUPRA_Born"]}
print("EARNED - TCQR: reserve, miss rate"); print("development", boot([X[p] for p in DEV])); print("ID.3 and Born", boot([X["VW_ID3"], X["CUPRA_Born"]]), "pooled", boot([X["VW_ID3"], X["CUPRA_Born"]], True))
for p in ("VW_ID3", "CUPRA_Born"): print(p, boot([X[p]]))

c = pd.read_csv("results/revise/car.csv"); c = c[c.platform.isin(["VW_ID3", "CUPRA_Born", "Renault_Zoe"])].groupby(["car", "method"])[["cover", "miss", "over"]].mean(); t = pd.read_csv("results/tesla_test/summary.csv").groupby("method")[["cover", "miss", "over"]].mean()
tm = {"OQRNN": "OQRNN", "Earned": "Earned", "Constant 0.02": "Constant 0.02"}
for m in ("OQRNN", "Constant 0.02"):
    D = (c.xs("Earned", level=1) - c.xs(m, level=1)).to_numpy(); D = np.vstack([D, (t.loc["Earned"] - t.loc[tm[m]]).to_numpy()]); S = np.array(list(itertools.product((1, -1), repeat=len(D)))); q = np.random.default_rng(0); B = D[q.integers(0, len(D), (10000, len(D)))].mean(1)
    for j, v in enumerate(("cover", "miss", "over")): print(f"NINE CARS earned - {m}: {v} {D[:, j].mean():+.3f} CI {np.percentile(B[:, j], [2.5, 97.5]).round(3)} better/worse {(D[:, j] > 0).sum()}/{(D[:, j] < 0).sum()} p {(np.abs(S @ D[:, j]) >= abs(D[:, j].sum()) - 1e-12).mean():.4f}")

d = pd.read_csv("results/earned_dev_L1.csv"); a = d.groupby(["method", "platform"])[["cert_share", "over"]].mean(); N = [m for m in d.method.unique() if m.startswith("earned") and "guard" not in m]; print(len(N), "settings")
full = a.groupby("method").mean(); ok = [m for m in N if full.over[m] <= 1.01 * full.over["TCQR"]]; print("chosen on all six:", max(ok, key=lambda m: full.cert_share[m]), full.loc[sorted(ok, key=lambda m: -full.cert_share[m])[:4]].round(4).to_dict("index"))
O = []
for p in DEV:
    z = a.drop(index=p, level=1).groupby("method").mean(); ok = [m for m in N if z.over[m] <= z.over["TCQR"]]; b = max(ok, key=lambda m: z.cert_share[m]); O.append((p, b, a.cert_share[(b, p)], a.cert_share[("TCQR", p)], a.over[(b, p)], a.over[("TCQR", p)]))
O = pd.DataFrame(O, columns=["p", "setting", "cert", "cert_tcqr", "over", "over_tcqr"]); print(O.round(3).to_string()); print("SETTINGS WITHOUT THE TESTED TYPE", O.mean(numeric_only=True).round(3).to_dict())

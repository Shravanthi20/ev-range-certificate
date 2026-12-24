"""E34 report, written before the run; rehearsed on the Zoe. python tesla_report.py [--rehearse]"""
import sys, os
if "--rehearse" in sys.argv: os.environ["E34_REHEARSE"] = "1"  # worker processes inherit it
REH = "E34_REHEARSE" in os.environ; sys.argv = sys.argv[:1] + ["--inputs=L1"]
import numpy as np, pandas as pd, certificate as K, earned as Q, revise_eval as V, zoe_report as ZR
from concurrent.futures import ProcessPoolExecutor
F = "results/zoe_test/Renault_Zoe.npz" if REH else "results/tesla_test/Tesla_Model_3.npz"
r = dict(np.load(F)); y, km = r["y"], r["km"]; n = len(y); wk = pd.to_datetime(pd.Series(r["t"])).dt.strftime("%G%V").to_numpy()


def seed(s):
    g = K.load("L1"); H = Q.spare_table(n); M = V.methods(r, s, g, H); M["Length-aware"] = ZR.bands(r, s)["Earned, scaled"]
    M["anytimeCP"] = (M["TCQR"][0], __import__("earned_eval").fang(r[f"o_{s}"][:, 2], y, r["src_hi"], "mixture"))
    c = [dict(level=a) | Q.stats(y, Q.earned(r[f"o_{s}"][:, 2], y, r["src_hi"], fixed=a)[0]) for a in V.LEV]
    return M, c


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex: O = list(ex.map(seed, range(3)))
    out = None if REH else "results/tesla_test/"; R = []; B = []; ST = {}
    bins = {"all": km > 0, "0.5-5": km <= 5, "5-10": (km > 5) & (km <= 10), "10-20": (km > 10) & (km <= 20), "20-50": (km > 20) & (km <= 50), ">50": km > 50, ">20": km > 20, "<=20": km <= 20}
    for s, (M, _) in enumerate(O):
        for m, (lo, hi) in M.items():
            q = Q.stats(y, hi); cov = (y >= lo) & (y <= hi); ST.setdefault(m, []).append(np.c_[cov, y > hi, np.maximum(hi - y, 0)])
            R.append(dict(seed=s, method=m, first=q["first"], cert=q["cert_share"], first20=cov[:20].mean(), miss5=(y - hi > 5).mean(), miss10=(y - hi > 10).mean(), full=(hi >= 100).mean(), alarm=q["alarm"]) | {k: v for k, v in V.row(y, lo, hi).items() if k != "n"})
            for b, k in bins.items(): B.append(dict(seed=s, method=m, bin=b) | V.row(y, lo, hi, k))
    R, B = pd.DataFrame(R), pd.DataFrame(B); C = pd.DataFrame(sum((c for _, c in O), []))
    a = R.groupby("method", sort=False).mean(numeric_only=True).drop(columns=["seed", "first"]); a.insert(0, "first", R.groupby("method")["first"].apply(lambda x: "/".join("-" if np.isinf(i) else str(int(i)) for i in x))); print(n, "trips", int((km > 20).sum()), "long,", round(y.sum() / km.sum(), 3), "pp/km"); print(a.round(3).to_string())
    print(B.groupby(["bin", "method"], sort=False)[["n", "cover", "miss", "over"]].mean().unstack(0)[["cover", "miss", "over"]].round(3).to_string())
    f = C.groupby("level")[["over", "cert_share", "miss"]].mean().sort_values("over"); print(f.round(3).T.to_string()); e = a.loc["Earned"]; same = np.interp(e.over, f.over, f.cert_share); print("P2 earned", round(e.cert, 3), "constant at same reserve", round(same, 3), "miss there", round(np.interp(e.over, f.over, f.miss), 3))
    u, inv = np.unique(wk, return_inverse=True); I = [np.flatnonzero(inv == i) for i in range(len(u))]; rng = np.random.default_rng(0); L = km > 20; S = {m: np.mean(v, 0) for m, v in ST.items()}; pick = [np.concatenate([I[i] for i in rng.integers(0, len(u), len(u))]) for _ in range(2000)]; P = []
    for m, b in [("Length-aware", "Earned")] + [("Earned", x) for x in ("OQRNN", "CQRmix", "PID", "TCQR", "Constant 0.02")] + [("Length-aware", x) for x in ("OQRNN", "CQRmix", "TCQR", "Constant 0.02")]:
        D = S[m] - S[b]
        for nm, w in (("all", np.ones(n, bool)), (">20 km", L)):
            X = np.array([D[k][w[k]].mean(0) for k in pick])
            for j, v in enumerate(("cover", "miss", "over")): P.append(dict(a=m, b=b, trips=nm, v=v, d=D[w][:, j].mean(), lo=np.percentile(X[:, j], 2.5), hi=np.percentile(X[:, j], 97.5)))
    P = pd.DataFrame(P); print(P.round(3).to_string()); o = [ (y - O[s][0]["Earned"][1]) for s in range(3)]; x = np.concatenate([z[z > 0] for z in o]); print("median miss size", round(np.median(x), 2), "MAE", [round(np.abs(y - r[f"o_{s}"][:, 1]).mean(), 2) for s in range(3)], "weeks", len(u))
    if out: R.to_csv(out + "summary.csv", index=False); B.to_csv(out + "distance.csv", index=False); C.to_csv(out + "curve.csv", index=False); P.to_csv(out + "bootstrap.csv", index=False)

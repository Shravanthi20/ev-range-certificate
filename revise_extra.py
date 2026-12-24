"""Extensions IX, R12. python revise_extra.py"""
import sys; sys.argv = sys.argv[:1] + ["--inputs=L1"]
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, certificate as K, earned as Q, revise_eval as R


def one(p):
    g = K.load("L1"); r = R.data(p, g); y = r["y"]; H = Q.spare_table(len(y)); A = {}; big = []
    for s in range(3):
        for m, (lo, hi) in R.methods(r, s, g, H).items():
            A.setdefault(m, []).append(np.c_[(y >= lo) & (y <= hi), y > hi, np.maximum(hi - y, 0)])
            if m in ("Earned", "OQRNN"): big.append(dict(platform=p, method=m, miss=(y > hi).mean(), gt5=(y - hi > 5).mean(), gt10=(y - hi > 10).mean(), gt20=(y - hi > 20).mean(), med=np.median((y - hi)[y > hi])))
    A = {m: np.mean(a, 0) for m, a in A.items()}; out = []
    if p in R.TEST:
        b = r["veh"] + pd.to_datetime(pd.Series(r["t"])).dt.strftime("_%G%V").to_numpy(); u, inv = np.unique(b, return_inverse=True); c = np.bincount(inv); rng = np.random.default_rng(0); k = rng.integers(0, len(u), (2000, len(u)))
        L = r["km"] > 20
        for m in ("OQRNN", "CQRmix", "PID", "TCQR", "Constant 0.02"):
            for nm, w in (("all", np.ones(len(y), bool)), (">20 km", L)):
                d = A["Earned"] - A[m]; q = np.stack([np.bincount(inv, d[:, j] * w, len(u)) for j in range(3)], 1); cw = np.bincount(inv, w, len(u)); B = q[k].sum(1) / cw[k].sum(1)[:, None]
                out.append(f"{p} Earned - {m} [{nm}] " + " | ".join(f"{v} {d[w, j].mean():+.3f} [{np.percentile(B[:, j], 2.5):+.3f}, {np.percentile(B[:, j], 97.5):+.3f}]" for j, v in enumerate(("cover", "miss", "reserve"))))
    return out, big


if __name__ == "__main__":
    with ProcessPoolExecutor(5) as ex: Z = list(ex.map(one, R.DEV + R.TEST))
    for o, _ in Z: print(*o, sep="\n")
    d = pd.DataFrame(sum((b for _, b in Z), [])); d["g"] = d.platform.where(~d.platform.isin(R.DEV), "Development"); print(d.groupby(["g", "platform", "method"]).mean(numeric_only=True).groupby(["g", "method"]).mean().round(4).to_string())
    for dl in (.01, .05, .10): print("delta", dl, {t: int(np.argmax(K.log_evidence(np.zeros(2000), np.arange(2000), t) >= np.log(1 / dl))) for t in (.05, .10, .15, .20)})
    e = pd.read_csv("results/earned_eval.csv"); e = e[e.level == "L1"]; print(e.groupby(["method", "platform"]).over.mean().groupby("method").mean().round(2).to_dict())
    k = pd.read_csv("results/revise/car.csv"); k = k[k.platform.isin(R.TEST) & (k.n >= 45)]; print(k.groupby("method").agg(runs=("n", "size"), cert=("first", lambda x: np.isfinite(x).sum()), share=("cert", "mean"), over=("over", "mean"), miss=("miss", "mean")).round(3).to_string())

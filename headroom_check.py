"""EXPLORATORY, hindsight only (uses test outcomes; NOT a method result). Upper limit on what smarter source borrowing
could gain over TCQR's equal pooling with m0 = 20: per target, the best source subset and best m0 picked after the fact."""
import sys
from concurrent.futures import ProcessPoolExecutor
TARGET_L = "L1"
def job(p):
    sys.argv = ["x", "--inputs=" + TARGET_L]
    g = {}
    exec(open("posthoc.py", encoding="utf-8").read().split("# ------------------------------------------------------------------ E6/E7")[0], g)
    np, calib, score = g["np"], g["calib"], g["score"]
    import pandas as pd
    T = pd.read_parquet("data/trips.parquet", columns=["platform"])
    r = g["RAW"][p]; y = r["y"]; src = T.platform[T.platform != p].to_numpy()
    assert len(src) == len(r["src_lo"])
    lo, hi = r["o_0"][:, 0], r["o_0"][:, 2]
    rows = []
    for s in ["all"] + sorted(set(src)):
        k = np.ones(len(src), bool) if s == "all" else src == s
        for m0 in (5, 20, 50, 100):
            q = score(y, *calib(lo, hi, y, r["src_lo"][k], r["src_hi"][k], m0=m0, aci=False))
            rows.append((p, s, m0, q["cover"].mean(), q["cover"][:20].mean(), q["wink"].mean(), q["wink"][:20].mean(), q["wink"][:50].mean()))
    return rows
if __name__ == "__main__":
    import pandas as pd
    PL = ["BMW_i3", "Leaf_EV", "PHEV_1.4L", "PHEV_1.5L", "PHEV_1.8L", "PHEV_2.0L"]
    with ProcessPoolExecutor(3) as ex:
        D = pd.DataFrame(sum(ex.map(job, PL), []), columns="target source m0 cov cov20 wink wink20 wink50".split())
    D.to_csv("results/headroom_L1.csv", index=False)
    base = D[(D.source == "all") & (D.m0 == 20)].set_index("target")
    for c in ("wink", "wink20", "wink50"):
        o = D.loc[D.groupby("target")[c].idxmin()].set_index("target")
        print(f"\n{c}: base {base[c].mean():.2f} -> hindsight best {o[c].mean():.2f}")
        print(pd.DataFrame(dict(base=base[c], best=o[c], source=o.source, m0=o.m0, cov20_base=base.cov20, cov20=o.cov20)).round(3).to_string())
    print("\none fixed m0, all sources:"); print(D[D.source == "all"].groupby("m0")[["cov", "cov20", "wink", "wink20", "wink50"]].mean().round(3).to_string())

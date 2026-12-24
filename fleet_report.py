"""Tables of Extensions XVI, F1-F3 and F6-F8. python fleet_report.py --inputs=L1"""
import numpy as np, pandas as pd
import fleet_eval as V
O = V.OUT; rd = lambda n: pd.read_csv(f"{O}{n}.csv"); ff = lambda v: "/".join("-" if not np.isfinite(i) else str(int(i)) for i in v)


def rates():
    """use of SOC per km, all trips of a type"""
    return {p: (lambda r: r["y"].sum() / r["km"].sum())(np.load(f"{O}{p}.npz")) for p in V.ALL}


def compare(methods=("Main", "Simple", "Published extension", "Published", "CQRmix", "TCQR")):
    S = rd("summary"); C = rd("curve"); R = rates(); a = S.groupby(["type", "method"]).mean(numeric_only=True); c = C.groupby(["type", "scaled", "level"]).mean(numeric_only=True); L = []
    for p in V.ALL:
        for m in methods:
            q = a.loc[(p, m)]
            for sc in (1, 0): k = V.constant(c.loc[(p, sc)], q.over, q.cert, q.miss); L.append(dict(type=p, method=m, scaled=sc, over=q.over, cert=q.cert, miss=q.miss, lost=q.lost, **k, km=(k["need"] - q.over) / R[p], km_mix=(a.loc[(p, "CQRmix")].over - q.over) / R[p], cert_mix=a.loc[(p, "CQRmix")].cert, miss_mix=a.loc[(p, "CQRmix")].miss))
    return pd.DataFrame(L)


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40); S = rd("summary"); order = V.METHODS
    a = S.groupby(["type", "method"]).agg(first=("first", ff), cert=("cert", "mean"), lost=("lost", "mean"), lost_red=("lost_reduced", "mean"), exposed=("exposed", "mean"), cover=("cover", "mean"), miss=("miss", "mean"), over=("over", "mean"), severe=("severe", "mean"), short=("short", "mean"), p95=("short95", "mean"), sev_first=("sev_first", ff), sev_cert=("sev_cert", "mean"), long_miss=("long_miss", "mean"), long_first=("long_first", ff), long_cert=("long_cert", "mean")).round(3)
    for p in V.ALL: print("\n" + p); print(a.loc[p].loc[order].to_string())
    X = compare(); X.to_csv(O + "compare.csv", index=False); print("\nSAME RESERVE / SAME CERTIFIED SHARE / SAME MISS RATE (constant margin with scaling)"); print(X[(X.scaled == 1) & X.method.isin(["Main", "Simple", "CQRmix"])].drop(columns="scaled").round(3).to_string())

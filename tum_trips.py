"""Build trips from the TUM UDS logs (VW ID.3 x2, CUPRA Born x5). Counting and data quality only; no forecasts.
A trip = consecutive speed samples with no gap or standstill longer than 5 min. Run: python -I tum_trips.py <uds_data dir> <out csv>"""
import sys, glob, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow.compute as pc, pyarrow as pa
GAP = 300.0
def one(f):
    p = pq.ParquetFile(f); parts = []
    for i in range(p.num_row_groups):
        t = p.read_row_group(i, columns=["time", "value_id", "value"])
        t = t.filter(pc.is_in(t["value_id"], value_set=pa.array([4, 15, 900])))
        parts.append((t["time"].to_numpy().astype("datetime64[ns]").astype("int64") / 1e9, t["value_id"].to_numpy(), t["value"].to_numpy()))
    t, k, v = (np.concatenate(x) for x in zip(*parts))
    o = np.argsort(t, kind="stable"); t, k, v = t[o], k[o], v[o]
    sig = {i: (t[(k == i) & np.isfinite(v)], v[(k == i) & np.isfinite(v)]) for i in (4, 15, 900)}
    g = sig[4][1] <= 200; sig[4] = (sig[4][0][g], sig[4][1][g])            # sensor glitches: speed > 200 km/h, SOC <= 0
    g = sig[900][1] > 0; sig[900] = (sig[900][0][g], sig[900][1][g])
    ts, sp = sig[4]; m = sp > 1.0; mt = ts[m]
    name = os.path.basename(f)[:-8]
    if not len(mt): return [], name
    br = np.flatnonzero(np.diff(mt) > GAP); a = mt[np.r_[0, br + 1]]; b = mt[np.r_[br, len(mt) - 1]]
    out = []
    for s, e in zip(a, b):
        i, j = np.searchsorted(ts, [s, e]); j += 1
        dt = np.diff(ts[i:j]); km = float(np.sum(np.where(dt < 5, dt, 0) * (sp[i:j][1:] + sp[i:j][:-1]) / 2) / 3600)
        st, sv = sig[900]; x, y = np.searchsorted(st, [s - 120, e + 120])
        at, av = sig[15]; c, d = np.searchsorted(at, [s - 60, e + 60])
        out.append(dict(vehicle=name, start=pd.Timestamp(s, unit="s"), min=(e - s) / 60, km=km, n_soc=y - x,
            soc0=sv[x] if y > x else np.nan, soc1=sv[y - 1] if y > x else np.nan,
            soc_lag0=st[x] - s if y > x else np.nan, soc_lag1=e - st[y - 1] if y > x else np.nan,
            temp=np.median(av[c:d]) if d > c else np.nan, lost=float(dt[dt >= 5].sum() / max(e - s, 1))))
    return out, name
if __name__ == "__main__":
    fs = sorted(glob.glob(sys.argv[1] + "/*.parquet"), key=os.path.getsize, reverse=True)
    with ProcessPoolExecutor(3) as ex: r = [x for q, _ in ex.map(one, fs) for x in q]
    d = pd.DataFrame(r).sort_values(["vehicle", "start"]); d["dsoc"] = d.soc0 - d.soc1; d.to_csv(sys.argv[2], index=False)
    ok = d[(d.km >= .5) & d.dsoc.notna() & (d.lost < .1) & (d.soc_lag0.abs() < 120) & (d.soc_lag1.abs() < 120)]
    print("raw", len(d), "usable", len(ok), "temp missing", ok.temp.isna().sum(), "dsoc<0", (ok.dsoc < 0).sum(), "km", d.km.sum().round())
    g = ok.groupby("vehicle"); print(g.agg(trips=("km", "size"), km_med=("km", "median"), km_p90=("km", lambda x: x.quantile(.9)), km_max=("km", "max"), d_med=("dsoc", "median"), d_p90=("dsoc", lambda x: x.quantile(.9)), d_max=("dsoc", "max"), t_min=("temp", "min"), t_max=("temp", "max"), first=("start", "min"), last=("start", "max")).round(1).to_string())
    print("pp/km", (ok[ok.km > 5].dsoc / ok[ok.km > 5].km).describe().round(3).to_dict()); print("soc step", np.unique(np.round(np.diff(np.unique(ok.soc0)), 2))[:6]); print(d[["n_soc","lost","soc_lag0","soc_lag1"]].describe().round(2).to_string())

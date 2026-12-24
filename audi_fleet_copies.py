"""Copy test for the Audi fleet data, before any use: do two cars share parts of their record, at any shift in time, odometer or SOC?
python -I audi_fleet_copies.py <car-data.parquet>"""
import sys, numpy as np, pandas as pd
d = pd.read_parquet(sys.argv[1]); d["v"] = d.VIN.astype("category").cat.codes.astype(np.int32); d = d.drop(columns="VIN").sort_values(["v", "Timestamp"], kind="stable").reset_index(drop=True); v = d.v.to_numpy(); t = d.Timestamp.to_numpy().astype("datetime64[s]").astype(np.int64); same = np.r_[False, v[1:] == v[:-1]]
print("rows", len(d), "cars", d.v.nunique(), "| exact repeats of a row:", int((same & (np.r_[0, np.diff(t)] == 0) & (np.r_[0, np.diff(d.SOC)] == 0) & (np.r_[0, np.diff(d.Mileage)] == 0)).sum()), "| from", d.Timestamp.min(), "to", d.Timestamp.max())
dt = np.r_[0, np.diff(t)]; dk = np.r_[0, np.diff(d.Mileage)]; ds = np.r_[0, np.diff(d.SOC)]
def share(cols, L, name, use=None):
    """windows of L consecutive changes; the same window in two different cars is a copy. cols are differences, so shifts do not matter."""
    use = same if use is None else use; ok = use.copy()
    for i in range(1, L): ok = ok & np.r_[np.zeros(i, bool), use[:-i]]
    h = np.zeros(len(d), np.uint64); M = np.uint64(1099511628211)
    for i in range(L):
        for c in cols: h = h * M + np.roll(c, i).astype(np.uint64) + np.uint64(7 * i + 3)
    x = pd.DataFrame(dict(h=h[ok], v=v[ok])).drop_duplicates(); n = x.groupby("h").v.size(); m = n[n > 1]; print(f"{name}: windows {ok.sum()}, found in more than one car: {len(m)}"); return x[x.h.isin(m.index)]
with np.errstate(over="ignore"):
    k0 = same & (dt >= 60); full, same = same, same; a = share([dt], 6, "six gaps between messages of at least one minute in a row", k0); mv = dk > 0
    q = d[mv & same].assign(dt=dt[mv & same], dk=dk[mv & same], ds=ds[mv & same])                    # movements only: independent of the messages in between
v = q.v.to_numpy(); same = np.r_[False, v[1:] == v[:-1]]; t = q.Timestamp.to_numpy().astype("datetime64[s]").astype(np.int64); g = np.r_[0, np.diff(t)]; d = q
with np.errstate(over="ignore"): c = share([g], 3, "three gaps between arrivals in a row, to the second"); e = share([g, q.SOC.to_numpy()], 2, "two gaps between arrivals with the SOC at arrival")
for n, x in (("a", a), ("c", c), ("e", e)):
    if len(x): p = x.merge(x, on="h"); p = p[p.v_x < p.v_y].groupby(["v_x", "v_y"]).size().sort_values(ascending=False); print(n, "pairs of cars", len(p), "most shared windows", p.head(5).to_dict())

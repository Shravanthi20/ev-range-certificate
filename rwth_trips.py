"""Trips and capacities of the RWTH fleet (doi:10.18154/RWTH-2024-01907): 6 Smart electric drive, 3 Mitsubishi i-MiEV / Peugeot iOn. No forecasts. Rules: PROTOCOL.md, E38.
python -I rwth_trips.py <data dir> capacity|trips <out csv>"""
import sys, glob, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
GAP = 300.0; kind = lambda v: "Smart_ED" if v.startswith("Smart") else "iMiEV_iOn"


def one(f):
    """as in tum_trips.py; every signal without its missing values"""
    d = pd.read_parquet(f, columns=["time_num", "Speed", "SoC_Real", "Temp_Ambient", "Odometer"]); t = (d.time_num.to_numpy() - 719529) * 86400; sig = {c: (t[np.isfinite(v)], v[np.isfinite(v)]) for c in ("Speed", "SoC_Real", "Temp_Ambient", "Odometer") for v in [d[c].to_numpy(float)]}
    g = sig["Speed"][1] <= 200; sig["Speed"] = (sig["Speed"][0][g], sig["Speed"][1][g]); g = sig["SoC_Real"][1] > 0; sig["SoC_Real"] = (sig["SoC_Real"][0][g], sig["SoC_Real"][1][g])
    ts, sp = sig["Speed"]; mt = ts[sp > 1.0]; br = np.flatnonzero(np.diff(mt) > GAP); a = mt[np.r_[0, br + 1]]; b = mt[np.r_[br, len(mt) - 1]]; out = []; name = os.path.basename(f)[:-8]
    for s, e in zip(a, b):
        i, j = np.searchsorted(ts, [s, e]); j += 1; dt = np.diff(ts[i:j]); km = float(np.sum(np.where(dt < 5, dt, 0) * (sp[i:j][1:] + sp[i:j][:-1]) / 2) / 3600)
        st, sv = sig["SoC_Real"]; x, y = np.searchsorted(st, [s - 120, e + 120]); at, av = sig["Temp_Ambient"]; c, q = np.searchsorted(at, [s - 60, e + 60]); ot, ov = sig["Odometer"]; u, w = np.searchsorted(ot, [s, e]); w = min(w, len(ot) - 1)
        out.append(dict(type=kind(name), vehicle=name, start=pd.Timestamp(s, unit="s"), end=pd.Timestamp(e, unit="s"), min=(e - s) / 60, km=km, odo=ov[w] - ov[u], n_soc=y - x, soc0=sv[x] if y > x else np.nan, soc1=sv[y - 1] if y > x else np.nan,
            soc_lag0=st[x] - s if y > x else np.nan, soc_lag1=e - st[y - 1] if y > x else np.nan, temp=np.median(av[c:q]) if q > c else np.nan, lost=float(dt[dt >= 5].sum() / max(e - s, 1)), jump=float(np.abs(np.diff(sv[x:y])).max()) if y > x + 1 else 0.))
    return out


def cap(f):
    d = pd.read_parquet(f, columns=["time_num", "Current", "Voltage", "SoC_Real", "test_number", "test_direction", "Odometer"]); O = []
    for (n, r), g in d.groupby(["test_number", "test_direction"]):
        g = g.dropna(subset=["Current", "Voltage"]); s = g.SoC_Real.dropna(); t = g.time_num.to_numpy() * 86400; dt = np.diff(t); p = (g.Current * g.Voltage).to_numpy(); e = float(np.sum(np.where(dt < 5, dt, 0) * (p[1:] + p[:-1]) / 2)) / 3.6e6
        if len(s): O.append(dict(car=os.path.basename(f).split("_")[0], test=n, direction=r, soc0=s.iloc[0], soc1=s.iloc[-1], kwh=e, km=g.Odometer.median(), hours=(t[-1] - t[0]) / 3600, gaps=float(dt[dt >= 5].sum() / 3600)))
    return O


if __name__ == "__main__":
    D, WHAT, OUT = sys.argv[1:4]
    if WHAT == "capacity":
        with ProcessPoolExecutor(3) as X: r = pd.DataFrame(sum(X.map(cap, sorted(glob.glob(D + "/capacity_test/*.parquet"))), []))
        r["cap"] = 100 * r.kwh.abs() / (r.soc0 - r.soc1).abs(); r["discharge"] = r.soc1 < r.soc0; r["type"] = r.car.map(kind); r.to_csv(OUT, index=False); q = r[r.discharge & (r.soc0 - r.soc1 >= 50)].sort_values(["car", "test"]).groupby("car").first(); print(q[["type", "test", "soc0", "soc1", "kwh", "cap", "km", "gaps"]].round(2).to_string()); print("capacity of the type:", q.groupby("type").cap.median().round(2).to_dict()); print(r.groupby(["car", "discharge"]).cap.describe()[["count", "min", "50%", "max"]].round(2).to_string())
    else:
        with ProcessPoolExecutor(3) as X: d = pd.DataFrame(sum(X.map(one, sorted(glob.glob(D + "/field_test/*.parquet"), key=os.path.getsize, reverse=True)), []))
        d = d.sort_values(["vehicle", "start"]).reset_index(drop=True); d["dsoc"] = d.soc0 - d.soc1; n = dict(short=d.km < .5, no_soc=d.dsoc.isna(), readings_missing=d.lost >= .1, soc_late=(d.soc_lag0.abs() >= 120) | (d.soc_lag1.abs() >= 120)); d["ok"] = ~np.any(list(n.values()), 0); d.to_csv(OUT, index=False)
        print("built", len(d), "left out:", {k: int(v.sum()) for k, v in n.items()}, "usable", int(d.ok.sum())); u = d[d.ok]; print(u.groupby(["type", "vehicle"]).agg(trips=("km", "size"), km=("km", "sum"), med=("km", "median"), gt20=("km", lambda v: int((v > 20).sum())), gt50=("km", lambda v: int((v > 50).sum())), temp_na=("temp", lambda v: int(v.isna().sum())), first=("start", "min"), last=("end", "max")).round(1).to_string())
        v = u.km / (u["min"] / 60); print("distance against odometer, trips over 5 km:", (u.km / u.odo)[(u.km > 5) & (u.odo > 0)].describe().round(3).to_dict(), "| mean speed max", round(v.max(), 1)); print("SOC rises by more than 10 pp:", int((u.dsoc < -10).sum()), "| largest SOC step inside a trip above 5 pp:", int((u.jump > 5).sum()))

"""Trips of the Tesla Model 3 from the TUM usage data (doi:10.14459/2026mp1845276). Counting only; no forecasts.
Drives that follow each other within 5 min without a rise in SOC are one trip, as in tum_trips.py. python -I tesla_trips.py <"driving data" dir> <out csv>"""
import sys, glob
import numpy as np, pandas as pd
num = lambda s: pd.to_numeric(s.astype(str).str.extract(r"(-?\d+\.?\d*)")[0])
if __name__ == "__main__":
    d = pd.read_csv(glob.glob(sys.argv[1] + "/Tesla/Drive-data*.csv")[0], encoding="utf-8").sort_values("start_date_ts")
    km = num(d.Distance) * np.where(d.Distance.str.strip().str.endswith("km"), 1, .001)
    d = pd.DataFrame(dict(a=d.start_date_ts / 6e4, b=d.end_date_ts / 6e4, km=km, s0=num(d["% Start"]), s1=num(d["% End"]), T=num(d.Temp), start=pd.to_datetime(d.Date, format="%d.%m.%Y, %H:%M:%S")))
    new = (d.a - d.b.shift() > 5) | (d.s0 > d.s1.shift()); g = d.groupby(new.cumsum())
    t = pd.DataFrame(dict(vehicle="TM3", start=g.start.first(), min=g.b.last() - g.a.first(), km=g.km.sum(), soc0=g.s0.first(), soc1=g.s1.last(), temp=g["T"].mean(), parts=g.size()))
    t["dsoc"] = t.soc0 - t.soc1; t.to_csv(sys.argv[2], index=False)
    k = t[(t.km >= .5) & (t["min"] > 0)]; v = k.km / (k["min"] / 60)
    print("drives", len(d), "trips", len(t), "usable (>=0.5 km)", len(k), ">20 km", (k.km > 20).sum(), ">50", (k.km > 50).sum(), "km", round(k.km.sum()), k.start.min(), k.start.max())
    print(k[["min", "km", "dsoc", "temp", "soc0", "parts"]].describe(percentiles=[.05, .25, .5, .75, .95]).round(1).to_string()); print("dsoc<0", (k.dsoc < 0).sum(), "0:", (k.dsoc == 0).sum(), "1:", (k.dsoc == 1).sum(), "speed>160", (v > 160).sum(), "missing", k.isna().sum().sum())
    L = k[k.km > 20]; print("pp/km >20 km", (L.dsoc / L.km).describe().round(3).to_dict(), "first 45 end", k.start.iloc[44])

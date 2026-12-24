"""PROTOCOL.md, Extensions XVIII (E40): trips of the 24 kWh Nissan Leaf of the project My Electric Avenue (EA Technology, Open Database License 1.0).
python -I leaf_fleet_trips.py <folder with EVTripData.csv and EVChargeData.csv> <out.parquet>
Prints counts, times and distances, and the capacity of the battery on the scale of the energy readings. The capacity uses only drives before the first start of the test."""
import sys, numpy as np, pandas as pd
REST, SHORT, SLOW, FAST = 5., .5, 5., 130.; T0 = pd.Timestamp("2014-10-06")       # min, km, km/h, km/h; first start of the test
D = sys.argv[1]; t = pd.read_csv(D + "/EVTripData.csv", encoding="utf-8-sig"); t.columns = ["id", "start", "stop", "m", "wh", "odo"]; raw = len(t); t = t.drop_duplicates(); one = len(t); t["start"] = pd.to_datetime(t.start); t["stop"] = pd.to_datetime(t.stop); names = np.sort(t.id.unique()); t["car"] = pd.Categorical(t.id, categories=names).codes.astype(int); t = t.sort_values(["car", "start"], kind="stable").reset_index(drop=True)
# capacity: energy between a full charge (12 of 12 bars) and the next charge from 6 bars or less, if the odometer shows no missing trip; median, before the first start
c = pd.read_csv(D + "/EVChargeData.csv", encoding="utf-8-sig").drop_duplicates(); c.columns = ["id", "a", "b", "s0", "s1"]; c["a"] = pd.to_datetime(c.a); c["b"] = pd.to_datetime(c.b); c = c.sort_values(["id", "a"], kind="stable"); c["next"] = c.groupby("id").a.shift(-1); c["left"] = c.groupby("id").s0.shift(-1); c = c[(c.s1 == 12) & (c.left <= 6) & (c.next < T0)]; Q = []
for k, d in c.groupby("id"):
    x = t[t.id == k]; s = x.start.to_numpy(); w = np.r_[0, np.cumsum(x.wh.to_numpy())]; m = np.r_[0, np.cumsum(x.m.to_numpy())] / 1000; od = x.odo.to_numpy()
    for i, j, z in zip(np.searchsorted(s, d.b.to_numpy()), np.searchsorted(s, d.next.to_numpy()), d.left.to_numpy()):
        if i < j < len(x) and abs(od[j] - od[i] - (m[j] - m[i])) <= max(1.5, .03 * (m[j] - m[i])): Q.append((w[j] - w[i]) / 1000 / (1 - z / 12))
cap = round(float(np.median(Q)), 1)
# trips: records without distance are no journeys; records with a rest of at most 5 min between them are one trip
u = t[(t.m > 0) & (t.stop >= t.start)]; rest = (u.start - u.groupby("car").stop.shift()).dt.total_seconds() / 60; g = u.assign(q=(~(rest <= REST)).cumsum()).groupby("q").agg(car=("car", "first"), start=("start", "first"), end=("stop", "last"), m=("m", "sum"), wh=("wh", "sum"), parts=("m", "size")).reset_index(drop=True)
g["km"], g["kwh"] = g.m / 1000, g.wh / 1000; g["min"] = (g.end - g.start).dt.total_seconds() / 60; sp = g.km / np.maximum(g["min"] / 60, 1e-9); far = g.km >= SHORT; g["ok"] = far & (sp >= SLOW) & (sp <= FAST); T = g.loc[far & (sp <= FAST), ["car", "start", "end", "min", "km", "kwh", "parts", "ok"]].reset_index(drop=True); T["cap"] = cap; T.to_parquet(sys.argv[2], index=False)
q = lambda x: np.round(np.percentile(x, [1, 10, 25, 50, 75, 90, 99]), 1).tolist(); o = T[T.ok]
print("records", raw, "| repeated", raw - one, "| without distance", int((t.m == 0).sum()), "| end before start", int((t.stop < t.start).sum()), "| trips", len(g), "| under 0.5 km", int((~far).sum()), "| faster than 130 km/h", int((far & (sp > FAST)).sum()), "| slower than 5 km/h", int((far & (sp < SLOW)).sum()), "| used", len(o), "of", o.car.nunique(), "cars", o.start.min().date(), "to", o.end.max().date())
print("without an energy reading (0 Wh):", int((o.kwh <= 0).sum()), "| distance (km)", q(o.km), "| duration (min)", q(o["min"]), "| over 20 km", round(float((o.km > 20).mean()), 3), "| capacity (kWh)", cap, "from", len(Q), "drives before", T0.date())
for d in ("2014-10-06", "2015-01-05", "2015-04-06", "2015-07-06"): a = pd.Timestamp(d); w = o[(o.start >= a) & (o.start < a + pd.Timedelta(days=91))]; print(d, "cars with a trip in the 13 weeks", w.car.nunique(), "trips", len(w))

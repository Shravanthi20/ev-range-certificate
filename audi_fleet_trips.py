"""PROTOCOL.md, Extensions XVII (E39): trips from the status messages of the Audi e-tron fleet (Mendeley Data 4ptsn8pzz2, time stamp, car, SOC, odometer).
python -I audi_fleet_trips.py <car-data.parquet> <out.parquet>
Prints counts, times and distances only; nothing about the use of SOC per distance."""
import sys, numpy as np, pandas as pd
REST, RISE, SLOW, FAST = 5., 2, 10., 130.                                       # min, pp, km/h, km/h
d = pd.read_parquet(sys.argv[1]).drop_duplicates(); names = np.sort(d.VIN.unique()); d["v"] = pd.Categorical(d.VIN, categories=names).codes; d = d.drop(columns=["VIN", "Home"]).sort_values(["v", "Timestamp", "Mileage"], kind="stable").reset_index(drop=True)
v = d.v.to_numpy(); t = d.Timestamp.to_numpy().astype("datetime64[s]").astype(np.int64); soc = d.SOC.to_numpy(); km = d.Mileage.to_numpy(); same = np.r_[False, v[1:] == v[:-1]]; dk = np.r_[0, np.diff(km)]; ds = np.r_[0, np.diff(soc)]
i = np.flatnonzero(same & (dk > 0)); fall = np.cumsum(same & (dk < 0)); rises = np.cumsum(np.where(same & (ds >= RISE), 1, 0))
# step q: from message i[q]-1 (last one before the odometer changes) to message i[q]; the next step joins the trip after a rest of at most 5 min without a charge
a, b = i[:-1], i[1:]; join = (v[a] == v[b]) & ((t[b - 1] - t[a]) / 60 <= REST) & (rises[b - 1] == rises[a]) & (fall[b] == fall[a]); first = np.r_[True, ~join]; last = np.r_[~join, True]; s, e = i[first] - 1, i[last]
T = pd.DataFrame(dict(car=v[s], start=d.Timestamp.to_numpy()[s], end=d.Timestamp.to_numpy()[e], km=(km[e] - km[s]).astype(float), soc0=soc[s], soc1=soc[e], rise=rises[e] - rises[s] > 0, odo=km[s])); T["min"] = (T.end - T.start).dt.total_seconds() / 60; T["dsoc"] = (T.soc0 - T.soc1).astype(float); sp = T.km / np.maximum(T["min"] / 60, 1e-9)
T["fresh"] = (sp >= SLOW) & (sp <= FAST); T["ok"] = T.fresh & ~T.rise; assert (T.km >= 1).all() and (T.end >= T.start).all(); T.to_parquet(sys.argv[2], index=False)
q = lambda x: np.round(np.percentile(x, [1, 10, 25, 50, 75, 90, 99]), 1).tolist(); g = T[T.ok]
print("cars", len(names), "messages without repeats", len(d), "| trips", len(T), "| slower than 10 km/h from the last message on (departure not recorded):", int((sp < SLOW).sum()), "| faster than 130 km/h:", int((sp > FAST).sum()), "| SOC rises by 2 points or more inside:", int(T.rise.sum()), "| used:", len(g), "of", g.car.nunique(), "cars")
print("distance (km)", q(g.km), "| duration (min)", q(g["min"]), "| over 20 km:", round(float((g.km > 20).mean()), 3), "| trips of one car that overlap:", int((g.start.to_numpy()[1:] < g.end.to_numpy()[:-1])[g.car.to_numpy()[1:] == g.car.to_numpy()[:-1]].sum()))
t0 = pd.Timestamp("2020-01-06 06:00"); E = d.v[(d.Timestamp >= t0 - pd.Timedelta(days=28)) & (d.Timestamp < t0)].unique(); np.save(sys.argv[2].replace('.parquet', '_eligible.npy'), E); c = len(E); w = g[(g.start >= t0) & (g.start < t0 + pd.Timedelta(days=28))]; print("cars that sent a message in the four weeks before 6 January 2020:", c, "| usable trips per car and day in the four weeks after it", round(len(w) / 28 / c, 2), "| trips under way on average per 100 cars", round(100 * float((w["min"]).sum()) / (28 * 1440 * c), 2))

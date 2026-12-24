"""E35 data: drives between charges (PROTOCOL.md, Extensions XIII). python -I drives_data.py <folder with data_train and data_test> <out.csv>"""
import sys, glob, os, re, numpy as np, pandas as pd
r, out = sys.argv[1:3]; L = []; C = ["seg_num", "t_start", "t_end", "mileage", "soc_start", "soc_end", "volt_start", "volt_end", "cap", "temp_ch"]; F = {}
for d in ("data_train", "data_test"):
    for f in glob.glob(f"{r}/{d}/*.xlsx"):
        b = os.path.basename(f)
        if not b.startswith("Lab"): x = pd.read_excel(f, usecols=C); F.setdefault(re.sub(r"_(fast|slow)_feature.xlsx", "", b), []).append(x)
F = {v: pd.concat(x).assign(t_start=lambda d: pd.to_datetime(d.t_start), t_end=lambda d: pd.to_datetime(d.t_end)).sort_values("t_start").drop_duplicates("t_start").reset_index(drop=True) for v, x in F.items()}
key = {v: set(zip(x.t_start, x.mileage.round(0))) for v, x in F.items()}; car = {v: v for v in F}
for a in sorted(F):                                                            # files that repeat the same car
    for b in sorted(F):
        if a < b and a[:5] == b[:5] and len(key[a] & key[b]) > 2: o, n = car[b], car[a]; car = {k: (n if c == o else c) for k, c in car.items()}
print("files", len(F), "cars", len(set(car.values())), {v: c for v, c in car.items() if v != c})
for v, x in F.items():
    a, b = x.shift(), x; k = (b.seg_num - a.seg_num) == 1
    L.append(pd.DataFrame(dict(type=v[:5], car=car[v], start=a.t_end, end=b.t_start, km=b.mileage - a.mileage, soc0=a.soc_end, soc1=b.soc_start, temp=a.temp_ch, cap_kwh=a["cap"] * (a.volt_start + a.volt_end) / 2000))[k])
D = pd.concat(L); n0 = len(D); D = D.drop_duplicates(["car", "start"]); n1 = len(D); D["dsoc"] = D.soc0 - D.soc1; D = D[(D.km >= .5) & (D.end > D.start)]; D["kwh100"] = D.dsoc * D.cap_kwh / D.km; D["ok"] = D.kwh100.between(8, 40)
D = D.sort_values(["type", "start"]).reset_index(drop=True); D.to_csv(out, index=False); print("consecutive", n0, "without repeats", n1, "with distance", len(D), "plausible", D.ok.sum())
print(D[D.ok].groupby("type").agg(cars=("car", "nunique"), drives=("km", "size"), km=("km", "median"), dsoc=("dsoc", "median"), smallest=("dsoc", "min"), total_km=("km", "sum"), t0=("start", "min"), t1=("end", "max")).round(1).to_string()); print("outside the range", D[~D.ok].groupby("type").size().to_dict(), "low", (D.kwh100 < 8).sum(), "high", (D.kwh100 > 40).sum())
c = D[D.ok].groupby("car").size(); print("cars with at least 45 drives", (c >= 45).sum())

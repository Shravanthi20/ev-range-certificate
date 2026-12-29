"""Checks the trip tables that the programs built from the raw files: number of rows and of usable trips, number of cars, and plausible values. Uses the selection rules of the test programs.
python validate_data.py [--audi-fleet=<trips.parquet>] [--leaf-fleet=<trips.parquet>]
Tables that are not there are named and left out. Exit code 1 if a table differs from the one of the article."""
import os, sys
import numpy as np, pandas as pd
opt = lambda k: next((a.split("=", 1)[1] for a in sys.argv if a.startswith(f"--{k}=")), None)
lag = lambda d: d.dsoc.notna() & (d.lost < .1) & (d.soc_lag0.abs() <= 120) & (d.soc_lag1.abs() <= 120)
# file, rows, usable trips, cars with usable trips, rule for a usable trip
TABLES = {
    "eVED and BMW i3 (development)": ("data/trips.parquet", 2478, {"BMW_i3": 70, "Leaf_EV": 485, "PHEV_1.4L": 791, "PHEV_1.5L": 184, "PHEV_1.8L": 87, "PHEV_2.0L": 861}, 27, lambda d: d.dist_km >= .5, lambda d: d.platform, "vehicle_id"),
    "VW ID.3 and CUPRA Born": ("results/tum_trips_raw.csv", 2991, {"CUP": 784, "ID": 1023}, 7, lambda d: (d.km >= .5) & lag(d), lambda d: d.vehicle.str.replace(r"\d", "", regex=True), "vehicle"),
    "Renault Zoe": ("results/zoe_trips_raw.csv", 509, {"all": 374}, 1, lambda d: (d.km >= .5) & lag(d), None, "vehicle"),
    "Tesla Model 3": ("results/tesla_trips_raw.csv", 1910, {"all": 1556}, 1, lambda d: (d.km >= .5) & (d["min"] > 0), None, "vehicle"),
    "Audi e-tron": ("results/etron_trips_raw.csv", 3335, {"all": 2521}, 1, lambda d: d.ok, None, "vehicle"),
    "Smart and i-MiEV/iOn": ("results/rwth_trips_raw.csv", 12601, {"Smart_ED": 7583, "iMiEV_iOn": 2132}, 9, lambda d: d.ok, lambda d: d.type, "vehicle"),
    "Audi e-tron fleet": (opt("audi-fleet"), 1416315, {"all": 977262}, None, lambda d: d.ok, None, "car"),
    "Nissan Leaf fleet": (opt("leaf-fleet"), 325333, {"all": 324412}, None, lambda d: d.ok, None, "car")}


def check(name, f, rows, used, cars, rule, group, car):
    d = pd.read_parquet(f) if f.endswith(".parquet") else pd.read_csv(f); q = d[rule(d)]; bad = []; n = q.groupby(group(q)).size().to_dict() if group else {"all": len(q)}
    if len(d) != rows: bad.append(f"{len(d)} rows instead of {rows}")
    if n != used: bad.append(f"usable trips {n} instead of {used}")
    if cars and q[car].nunique() != cars: bad.append(f"{q[car].nunique()} cars instead of {cars}")
    km = q["km"] if "km" in q else q.dist_km; t = q["min"] if "min" in q else q.duration_min
    if not (np.isfinite(km).all() and (km > 0).all()): bad.append("a usable trip without a distance")
    if not (t > 0).all(): bad.append("a usable trip without a duration")
    if "dsoc" in q and not q.dsoc.between(-100, 100).all(): bad.append("SOC use outside -100 to 100 pp")
    if "end" in q and not (pd.to_datetime(q.end) >= pd.to_datetime(q.start)).all(): bad.append("a trip that ends before it starts")
    if q.duplicated().any(): bad.append(f"{int(q.duplicated().sum())} identical rows")
    print(f"{'WRONG' if bad else 'ok   '} {name}: {len(d)} rows, usable {', '.join(f'{k} {v}' if k != 'all' else str(v) for k, v in n.items())}" + ("  <- " + "; ".join(bad) if bad else "")); return not bad


if __name__ == "__main__":
    ok = True; missing = []
    for name, (f, *r) in TABLES.items():
        if not f or not os.path.exists(f): missing.append(f"{name} ({f or 'give the file, see the first lines of this program'})")
        else: ok &= check(name, f, *r)
    for m in missing: print("not here:", m)
    sys.exit(0 if ok else 1)

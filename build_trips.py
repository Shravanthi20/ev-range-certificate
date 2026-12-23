"""Build one row per trip from eVED (Nissan Leaf + PHEVs in battery-only driving) and the BMW i3 dataset.

Only information that is available before the trip is used as model input:
planned route (distance, elevation gain/loss, map speed limits), a planned duration (ETA proxy),
start SOC, outside temperature at departure, time of day / season, vehicle specification.
The target is the SOC drop over the trip (percentage points).
"""
import glob
import numpy as np
import pandas as pd

import os
ROOT = os.environ.get("EV_DATA_ROOT", "raw_data")          # folder with eVED/, VED-master/ and BMWi3/
OUT = "data"
os.makedirs(OUT, exist_ok=True)
import sys
ENGINE_MAX = float(next((x.split("=")[1] for x in sys.argv if x.startswith("--engine-max=")), "0.02"))   # main: 2 %
OUT_FILE = next((x.split("=")[1] for x in sys.argv if x.startswith("--out=")), f"{OUT}/trips.parquet")

static = pd.read_excel(f"{ROOT}/VED-master/Data/VED_Static_Data_PHEV&EV.xlsx")
static["platform"] = np.where(static.EngineType == "EV", "Leaf_EV",
                              "PHEV_" + static["Engine Configuration & Displacement"].str.extract(r"(\d\.\dL)")[0])
static["mass_kg"] = static["Generalized_Weight"] * 0.4536
ids = set(static.VehId)

COLS = ["DayNum", "VehId", "Trip", "Timestamp(ms)", "Vehicle Speed[km/h]", "Engine RPM[RPM]", "OAT[DegC]",
        "HV Battery SOC[%]", "HV Battery Current[A]", "HV Battery Voltage[V]", "Elevation Smoothed[m]",
        "Speed Limit[km/h]", "Intersection", "Bus Stops", "Focus Points", "Air Conditioning Power[kW]",
        "Heater Power[Watts]"]


def trip_features_ved(g):
    g = g.sort_values("Timestamp(ms)")
    t = g["Timestamp(ms)"].to_numpy() / 1000.0
    v = np.nan_to_num(g["Vehicle Speed[km/h]"].to_numpy()) / 3.6
    if len(t) < 3:
        return None
    seg = np.r_[0, np.diff(t)] * v                      # metres per sample
    dist = seg.sum() / 1000
    soc = g["HV Battery SOC[%]"].dropna()
    if len(soc) < 5 or dist < 0.5:
        return None
    elev = g["Elevation Smoothed[m]"].interpolate().bfill().ffill().to_numpy()
    de = np.diff(elev)
    sl = pd.to_numeric(g["Speed Limit[km/h]"].astype(str).str.extract(r"(\d+\.?\d*)")[0], errors="coerce").to_numpy(float)
    w = seg / max(seg.sum(), 1e-9)
    slv = np.where(np.isnan(sl), np.nan, sl)
    ok = ~np.isnan(slv)
    sl_mean = np.sum(w[ok] * slv[ok]) / max(w[ok].sum(), 1e-9) if ok.any() else np.nan
    oat = g["OAT[DegC]"].dropna()
    rpm = g["Engine RPM[RPM]"].fillna(0)
    i, vlt = g["HV Battery Current[A]"].to_numpy(float), g["HV Battery Voltage[V]"].to_numpy(float)
    dt = np.r_[0, np.diff(t)]
    pe = i * vlt * dt
    e_kwh = np.nansum(pe) / 3.6e6 if np.isfinite(pe).sum() > 0.5 * len(pe) else np.nan
    def count(col):                                     # number of distinct map objects passed
        x = g[col].notna().to_numpy().astype(int)
        return int(np.sum(np.diff(np.r_[0, x]) == 1))
    day = float(g.DayNum.iloc[0])
    start = pd.Timestamp("2017-11-01") + pd.to_timedelta(day - 1, unit="D")
    return dict(
        dist_km=dist, duration_min=(t[-1] - t[0]) / 60,
        elev_gain_m=de[de > 0].sum(), elev_loss_m=-de[de < 0].sum(),
        speed_limit_mean=sl_mean, share_sl_high=float(np.sum(w[ok & (slv >= 88)])) if ok.any() else np.nan,
        intersections_per_km=count("Intersection") / dist, bus_stops_per_km=count("Bus Stops") / dist,
        focus_points_per_km=count("Focus Points") / dist,
        oat_c=oat.iloc[0] if len(oat) else np.nan, soc_start=soc.iloc[0], soc_end=soc.iloc[-1],
        engine_on_share=float((rpm > 300).mean()), batt_energy_kwh=e_kwh,
        hvac_kw_mean=np.nanmean(np.r_[g["Air Conditioning Power[kW]"].to_numpy(float),
                                      g["Heater Power[Watts]"].to_numpy(float) / 1000]) if
        g[["Air Conditioning Power[kW]", "Heater Power[Watts]"]].notna().any().any() else np.nan,
        start_time=start)


def build_ved():
    import os
    cache = f"{OUT}/eved_ev_phev_rows.parquet"
    if os.path.exists(cache):
        d = pd.read_parquet(cache)
    else:
        parts = []
        for f in sorted(glob.glob(f"{ROOT}/eVED/eVED_*_week.csv")):
            x = pd.read_csv(f, usecols=lambda c: c in COLS, low_memory=False)
            parts.append(x[x.VehId.isin(ids)])
        d = pd.concat(parts)
        for c in ["Speed Limit[km/h]", "Intersection", "Bus Stops", "Focus Points"]:
            d[c] = d[c].astype(str).replace("nan", None)
        d.to_parquet(cache)
    rows = []
    for (vid, trip), g in d.groupby(["VehId", "Trip"]):
        r = trip_features_ved(g)
        if r:
            r.update(vehicle_id=f"VED_{int(vid)}", trip_id=int(trip))
            rows.append(r)
    T = pd.DataFrame(rows)
    st = static.set_index(static.VehId.map(lambda v: f"VED_{int(v)}"))
    T["platform"] = T.vehicle_id.map(st.platform)
    T["is_phev"] = T.platform.str.startswith("PHEV").astype(int)
    T["mass_kg"] = T.vehicle_id.map(st.mass_kg)
    T["source"] = "eVED"
    # PHEV: keep battery-only (charge-depleting, engine off) trips only
    T = T[(T.is_phev == 0) | (T.engine_on_share < ENGINE_MAX)]
    return T


def build_i3():
    ov = pd.read_excel(f"{ROOT}/BMWi3/Measurement Data/Overview.xlsx").dropna(subset=["Trip"])
    rows = []
    for _, o in ov.iterrows():
        x = pd.read_csv(f"{ROOT}/BMWi3/Measurement Data/{o.Trip}.csv", sep=";", encoding="latin-1")
        x.columns = [c.strip().replace("]]]", "]") for c in x.columns]
        amb = [c for c in x.columns if c.startswith("Ambient Temperature")][0]
        t = x["Time [s]"].to_numpy()
        v = x["Velocity [km/h]"].to_numpy() / 3.6
        seg = np.r_[0, np.diff(t)] * v
        el = x["Elevation [m]"].rolling(50, min_periods=1, center=True).mean().to_numpy()
        de = np.diff(el)
        soc = x["SoC [%]"].dropna()
        p = x["Battery Voltage [V]"] * x["Battery Current [A]"]
        ds = str(o.Date).replace("_", "-", 2)
        start = pd.to_datetime(ds[:10] + " " + ds[11:].replace("-", ":"), errors="coerce")
        heat = x["Heating Power CAN [kW]"].mean() + x["AirCon Power [kW]"].mean()
        rows.append(dict(
            vehicle_id="i3_TUM", trip_id=o.Trip, platform="BMW_i3", is_phev=0, mass_kg=1270 + 100, source="BMWi3",
            dist_km=seg.sum() / 1000, duration_min=(t[-1] - t[0]) / 60,
            elev_gain_m=de[de > 0].sum(), elev_loss_m=-de[de < 0].sum(),
            speed_limit_mean=np.nan, share_sl_high=np.nan, intersections_per_km=np.nan,
            bus_stops_per_km=np.nan, focus_points_per_km=np.nan,
            oat_c=x["Ambient Temperature [°C]"].iloc[0] if "Ambient Temperature [°C]" in x else x.filter(like="Ambient").iloc[0, 0],
            soc_start=soc.iloc[0], soc_end=soc.iloc[-1], engine_on_share=0.0,
            batt_energy_kwh=-(p * np.r_[0, np.diff(t)]).sum() / 3.6e6, hvac_kw_mean=heat, start_time=start))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ved = build_ved()
    i3 = build_i3()
    T = pd.concat([ved, i3], ignore_index=True)
    T["trip_id"] = T.trip_id.astype(str)
    T["dsoc"] = T.soc_start - T.soc_end
    T = T[(T.dist_km >= 0.5) & (T.duration_min > 1)].copy()
    T = T.sort_values(["vehicle_id", "start_time", "trip_id"]).reset_index(drop=True)
    T.to_parquet(OUT_FILE)
    print(T.groupby("platform").agg(trips=("dsoc", "size"), vehicles=("vehicle_id", "nunique"),
                                    km_med=("dist_km", "median"), dsoc_med=("dsoc", "median"),
                                    oat_med=("oat_c", "median"), e_kwh_med=("batt_energy_kwh", "median")).round(2))

"""SOC-Bench protocol: leave-one-platform-out, online, leakage-checked evaluation of pre-trip trip-end SOC
forecasts with prediction intervals.

A method implements three calls:
    fit(source: pd.DataFrame)                          -> None   (labelled source-platform trips)
    predict(trip: pd.Series) -> (lo, point, hi)        dSOC in percentage points, at the DEPARTURE of the trip
    update(trip: pd.Series, y: float, energy_kwh: float) -> None   (what the BMS reports at its ARRIVAL)
The evaluator works in event time: before a prediction, all trips that have ended by then are passed to update(), in the
order of their ends (recorded start plus recorded duration; arrivals first at equal times). Trips overlap, so an update
need not belong to the last prediction; trip.name identifies the trip in both calls.
"""
from __future__ import annotations
import numpy as np
import pandas as pd

LABELS = ("dsoc", "soc_end", "batt_energy_kwh", "y_e")
POST_TRIP = LABELS + ("duration_min", "hvac_kw_mean", "engine_on_share")   # never allowed as inputs
NOISE = {"L0": dict(d=0.0, eta=0.10, elev=0.0, veh_eta=0.0),
         "L1": dict(d=0.05, eta=0.20, elev=0.15, veh_eta=0.0),
         "L2": dict(d=0.15, eta=0.35, elev=0.30, veh_eta=0.10)}
FEATURES = ["dist_km", "eta_min", "plan_speed", "elev_gain_m", "elev_loss_m", "soc_start", "oat_c", "hour_s",
            "hour_c", "doy_s", "doy_c", "is_phev", "mass_kg", "cap_kwh", "speed_limit_mean", "share_sl_high",
            "intersections_per_km", "bus_stops_per_km", "focus_points_per_km"]


def load_trips(path: str, level: str = "L1") -> pd.DataFrame:
    """Load the trip table built by build_trips.py and add pre-trip planner inputs at noise level L0/L1/L2
    (fixed seeds, so every user gets identical inputs)."""
    T = pd.read_parquet(path)
    T = T[T.dsoc.notna()].reset_index(drop=True)
    nz = NOISE[level]
    T["eta_min"] = T.duration_min * np.exp(np.random.default_rng(0).normal(0, nz["eta"], len(T)))
    if level != "L0":
        r = np.random.default_rng(10)
        vb = {v: np.exp(r.normal(0, nz["veh_eta"])) for v in sorted(T.vehicle_id.unique())}
        T["eta_min"] *= T.vehicle_id.map(vb)
        T["dist_km"] = T.dist_km * np.exp(r.normal(0, nz["d"], len(T)))
        T["elev_gain_m"] = T.elev_gain_m * np.exp(r.normal(0, nz["elev"], len(T)))
        T["elev_loss_m"] = T.elev_loss_m * np.exp(r.normal(0, nz["elev"], len(T)))
    T["plan_speed"] = T.dist_km / (T.eta_min / 60)
    h = T.start_time.dt.hour + T.start_time.dt.minute / 60
    doy = T.start_time.dt.dayofyear
    T["hour_s"], T["hour_c"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
    T["doy_s"], T["doy_c"] = np.sin(2 * np.pi * doy / 365), np.cos(2 * np.pi * doy / 365)
    iso = T.start_time.dt.isocalendar()
    T["block"] = T.vehicle_id + "_" + iso.year.astype(str) + "_" + iso.week.astype(str)
    return T


def source_capacities(S: pd.DataFrame) -> pd.Series:
    """Usable capacity per SOURCE platform: median |pack energy| / dSOC over trips with dSOC >= 3 pp."""
    ok = S.dsoc >= 3
    return (S.batt_energy_kwh.abs() / S.dsoc * 100)[ok].groupby(S.platform[ok]).median()


def online_capacity(e_past: np.ndarray, d_past: np.ndarray, c0: float, m: float = 0.5) -> float:
    """Capacity estimate before the next trip, from the target's completed trips only (shrunk to c0)."""
    ok = (d_past >= 3) & np.isfinite(e_past)
    return (np.abs(e_past[ok]).sum() + m * c0) / (d_past[ok].sum() / 100 + m)


def folds(T: pd.DataFrame):
    for p in sorted(T.platform.unique()):
        yield p, T[T.platform != p].copy(), T[T.platform == p].sort_values("start_time").reset_index(drop=True)


def check_no_leakage(feature_names) -> None:
    bad = [f for f in feature_names if f in POST_TRIP]
    if bad:
        raise ValueError(f"post-trip quantities used as inputs: {bad}")


def evaluate(method_factory, T: pd.DataFrame, feature_names=FEATURES) -> dict:
    """Run the online leave-one-platform-out protocol. method_factory() returns a fresh method object."""
    check_no_leakage(feature_names)
    out = {}
    for target, S, Tt in folds(T):
        cap = source_capacities(S)
        S = S.assign(cap_kwh=S.platform.map(cap))
        S = S.assign(y_e=S.dsoc * S.cap_kwh / 100)
        c0 = float(np.median(cap))
        m = method_factory()
        m.fit(S)
        e_hist, d_hist, rows, waiting = [], [], [], []

        def arrivals(now):                                                       # labels of the trips that have ended
            waiting.sort(key=lambda w: w[:2])
            while waiting and (now is None or waiting[0][0] <= now):
                _, _, x, y, e = waiting.pop(0)
                m.update(x, y, e)
                e_hist.append(e); d_hist.append(y)
        for i, trip in Tt.iterrows():
            arrivals(trip.start_time)
            x = trip.drop(labels=[c for c in LABELS if c in trip.index])          # labels hidden
            x["cap_kwh"] = online_capacity(np.array(e_hist), np.array(d_hist), c0)
            lo, pt, hi = m.predict(x)
            y, e = float(trip.dsoc), float(trip.batt_energy_kwh)
            rows.append(dict(lo=lo, point=pt, hi=hi, y=y, block=trip.block, oat_c=trip.oat_c,
                             dist_km=trip.dist_km, soc_start=trip.soc_start))
            waiting.append((trip.start_time + pd.Timedelta(minutes=float(trip.duration_min)), i, x, y, e))
        arrivals(None)
        out[target] = pd.DataFrame(rows)
    return out

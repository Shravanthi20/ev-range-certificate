"""PROTOCOL.md, Extensions XXII: GPS track of the eVED trips of the development data.
python route_gps.py   ->  data/route_gps.parquet (one row per sample; not public, it holds positions)"""
import glob, os, time
from concurrent.futures import ProcessPoolExecutor
import pandas as pd, pyarrow as pa, pyarrow.csv as pc
COLS = ["VehId", "Trip", "Timestamp(ms)", "Latitude[deg]", "Longitude[deg]", "Matchted Latitude[deg]", "Matched Longitude[deg]", "Vehicle Speed[km/h]"]


def one(f):
    T = pd.read_parquet("data/trips.parquet"); T = T[T.source == "eVED"]; key = set(zip(T.vehicle_id.str[4:].astype(int), T.trip_id.astype(int)))
    x = pc.read_csv(f, read_options=pc.ReadOptions(use_threads=False), convert_options=pc.ConvertOptions(include_columns=COLS, column_types={c: pa.float64() for c in COLS})).to_pandas(); x = x[x.VehId.isin({k[0] for k in key})]
    return x[[k in key for k in zip(x.VehId.astype(int), x.Trip.astype(int))]]


if __name__ == "__main__":
    t0 = time.time(); F = sorted(glob.glob("../../datasets/eVED/eVED_*_week.csv"), key=os.path.getsize, reverse=True)
    with ProcessPoolExecutor(4) as ex: D = pd.concat(ex.map(one, F), ignore_index=True)
    D.columns = ["veh", "trip", "ms", "lat", "lon", "mlat", "mlon", "speed"]; D = D.sort_values(["veh", "trip", "ms"], kind="stable").reset_index(drop=True); D.to_parquet("data/route_gps.parquet", index=False)
    print(len(F), "files", len(D), "samples", D.groupby(["veh", "trip"]).ngroups, "trips", round(time.time() - t0), "s"); print(D[["lat", "lon", "mlat", "mlon"]].describe(percentiles=[.001, .01, .99, .999]).to_string()); print(D.isna().mean().to_string())

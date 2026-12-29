"""PROTOCOL.md, Extensions XXII, R4: 57 trips of a Nissan Leaf e+ and a Dacia Spring with routes planned beforehand (DEVRT, Arregui et al., Data 2026, 11, 91; licence in the readme of the data: CC BY-NC-SA 4.0).
python devrt_test.py --inputs=L1   ->  results/route/devrt.csv, devrt_trips.csv"""
import glob, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd, torch
torch.set_num_threads(2)
ROOT = "../../datasets/DEVRT/"; OUT = "results/route/"; CAR = {"NISSAN": ("Nissan Leaf e+", 59., 1730.), "DACIA": ("Dacia Spring", 25., 1000.)}; BROKEN = {"025"}


def km(c):
    c = np.radians(np.asarray(c, float)[:, :2]); a = np.sin(np.diff(c[:, 1]) / 2) ** 2 + np.cos(c[:-1, 1]) * np.cos(c[1:, 1]) * np.sin(np.diff(c[:, 0]) / 2) ** 2; return float((2 * 6371.0088 * np.arcsin(np.sqrt(a))).sum())


def seconds(s): return s.astype(str).str.extract(r"(\d+):(\d+(?:\.\d+)?)$").astype(float).to_numpy() @ np.array([60., 1.])


def trips():
    R = []
    for f in sorted(glob.glob(ROOT + "*/2023*.csv")):
        x = pd.read_csv(f); day, car, a, b, i = os.path.basename(f)[:-4].split("_"); t = seconds(x.timestamp_gps_utc); plan = json.load(open(f"{ROOT}route_plans/{a}_{b}.geojson", encoding="utf-8-sig"))["geometry"]["coordinates"]; T = pd.to_numeric(x.amb_temp, errors="coerce").dropna()
        R.append(dict(id=i, car=car, day=day, route=f"{a}_{b}", journey=round(float(seconds(x.start_timestamp)[0]), 1), minutes=float((np.diff(t) % 3600).sum()) / 60, driven_km=float(x.cumul_dist.max()), plan_km=km(plan), soc0=float(x.soc.iloc[0]), soc1=float(x.soc.iloc[-1]), temp=float(T.iloc[0]) if len(T) else np.nan, stamp=pd.to_datetime(x.timestamp_data_utc.iloc[0], dayfirst=True) if car == "NISSAN" else pd.NaT))
    D = pd.DataFrame(R); D["eta_min"] = D.minutes * np.exp(np.random.default_rng(41).normal(0, .20, len(D))); L = D[D.car == "NISSAN"].set_index(["day", "route", "journey"]); k = pd.MultiIndex.from_frame(D[["day", "route", "journey"]]); D["stamp"], D["temp"] = L.stamp.reindex(k).to_numpy(), L.temp.reindex(k).to_numpy(); assert D.stamp.notna().all() and D.temp.notna().all()
    D["start_time"] = D.stamp + pd.Timedelta(hours=2); D["dsoc"] = D.soc0 - D.soc1; return D[~D.id.isin(BROKEN)].reset_index(drop=True)


def seed(e):
    torch.set_num_threads(2); import route_errors as Z, final_test as F, rwth_test as W, tesla_test as TS; E = F.E; net = E._b3_train(E.T, e, *TS.CFG[0])[:3]; D = trips(); O = {}
    for car, (n, cap, mass) in CAR.items():
        d = D[D.car == car].sort_values("start_time", kind="stable").reset_index(drop=True); h = d.start_time.dt.hour + d.start_time.dt.minute / 60; y = d.start_time.dt.dayofyear
        X = pd.DataFrame(dict(start_time=d.start_time, end_time=d.start_time + pd.to_timedelta(d.minutes, unit="min"), dsoc=d.dsoc, dist_km=d.plan_km, eta_min=d.eta_min, elev_gain_m=0., elev_loss_m=0., soc_start=d.soc0, oat_c=d.temp, hour_s=np.sin(2*np.pi*h/24), hour_c=np.cos(2*np.pi*h/24), doy_s=np.sin(2*np.pi*y/365), doy_c=np.cos(2*np.pi*y/365), is_phev=0, mass_kg=mass, cap_kwh=cap)); X["plan_speed"] = X.dist_km / (X.eta_min / 60); X["e_phys"] = E.physics_kwh(X); X["y_e"] = X.dsoc * cap / 100; O[car] = (X, d, W.online(*net, X, *TS.CFG[1]))
    return O


if __name__ == "__main__":
    import fleet_core as C, fleet_eval as V
    with ProcessPoolExecutor(3) as ex: A = list(ex.map(seed, range(3)))
    m = C.load("Tesla_Model_3"); R, Q = [], []
    for car, (n, *_) in CAR.items():
        X, d, _ = A[0][car]; r = dict(y=X.dsoc.to_numpy(), km=d.driven_km.to_numpy(), plan=d.plan_km.to_numpy(), veh=np.full(len(X), n), start=X.start_time.to_numpy(), end=X.end_time.to_numpy(), src_lo=m["src_lo"], src_hi=m["src_hi"], smed=m["smed"]) | {f"o_{s}": A[s][car][2] for s in range(3)}; s = C.Rec(r); lim = C.limits(len(s.y)); fd = d.driven_km / d.plan_km; assert (s.idx == np.arange(len(s.y))).all()
        print(n, len(X), "trips; driven over planned distance: median", round(fd.median(), 3), "range", fd.min().round(3), fd.max().round(3), "; spread", round(float(np.log(fd).std()), 3), "; SOC used", X.dsoc.min(), "to", X.dsoc.max())
        for e in range(3):
            for k in ("OQRNN", "CQRmix", "TCQR", "Constant 0.02, scaled", "Main"):
                lo, hi, lev = s.method(e, lim, k); q = V.measures(s, lo, hi, lev, lim); S, T = int((s.y > hi).sum()), len(s.y); g = np.linspace(.001, .999, 999); U = next((t for t in g if np.log(np.mean([(1 - b) ** S / (1 - b * t) ** T for b in C.B])) >= C.LOG), 1.); R.append(dict(car=n, seed=e, method=k, trips=T, misses=S, upper_limit=round(float(U), 3)) | {z: q[z] for z in ("cover", "miss", "over", "severe", "first")} | dict(mae=float(np.abs(s.o[e][:, 1] - s.y).mean())))
                if k == "Main": Q.append(d[["id", "route", "plan_km", "driven_km", "dsoc"]].assign(car=n, seed=e, median=s.o[e][:, 1], lower=lo, upper=hi))
    R = pd.DataFrame(R); R.to_csv(OUT + "devrt.csv", index=False); pd.concat(Q).round(4).to_csv(OUT + "devrt_trips.csv", index=False); pd.set_option("display.width", 220); print(R.groupby(["car", "method"], sort=False).agg(trips=("trips", "first"), misses=("misses", lambda v: "/".join(map(str, v))), limit=("upper_limit", "mean"), cover=("cover", "mean"), over=("over", "mean"), severe=("severe", "mean"), mae=("mae", "mean")).round(3).to_string())

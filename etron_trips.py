"""Sessions and trips of the Audi e-tron from the Stanford BMS data (doi:10.25740/yx490wc6642). No forecasts. Rules: PROTOCOL.md, Extensions XV.
python -I etron_trips.py <data dir> sessions|capacity|trips <out csv>
<data dir>/parts/{Driving,Charging}: the parts of each file with odometer, SOC, temperatures; <data dir>/charge_full: the first charging files, complete"""
import sys, io, os, glob, struct, zlib
import numpy as np, pandas as pd, scipy.io as sio
from concurrent.futures import ProcessPoolExecutor


def elements(b):
    """MATLAB 5 file as separate variables; an incomplete last element is dropped"""
    i, out = 128, {}
    while i + 8 <= len(b):
        n = struct.unpack("<II", b[i:i + 8])[1]
        if i + 8 + n > len(b): break
        try: m = sio.loadmat(io.BytesIO(b[:128] + b[i:i + 8 + n]), squeeze_me=True, struct_as_record=False); out |= {k: v for k, v in m.items() if not k.startswith("_")}
        except Exception: pass
        i += 8 + n
    return out


def first_soc(b):
    """first SOC value of a charging file, of which only the first 4 kB after the odometer were fetched"""
    n = struct.unpack("<II", b[128:136])[1]; i = 136 + n; d = zlib.decompressobj().decompress(b[i + 8:]); k = 8
    def el(k):                                               # one element: (type, start of the data, start of the next element)
        t, m = struct.unpack("<II", d[k:k + 8])
        return (t & 0xffff, k + 4, k + 8) if t >> 16 else (t, k + 8, k + 8 + (m + 7) // 8 * 8)
    for _ in range(2): k = el(k)[2]                          # flags, dimensions
    j = el(k); assert b"SOC_pack_bms" in d[j[1]:j[1] + 16]; k = j[2]
    for _ in range(2): k = el(k)[2]                          # length and names of the fields
    k += 8                                                   # first field ("data"): a matrix
    for _ in range(3): k = el(k)[2]                          # flags, dimensions, empty name
    t, a, _ = el(k); v = np.frombuffer(d[a:a + 8], {9: "<f8", 7: "<f4", 2: "<u1", 4: "<u2", 3: "<i2"}[t]); return float(v[0])


def session(f):
    m = elements(open(f, "rb").read()); r = dict(kind=os.path.basename(os.path.dirname(f)), start=os.path.basename(f)[:15], odo=float(np.ravel(m.get("Mileage_bms", np.nan))[0]) if np.size(m.get("Mileage_bms", np.nan)) else np.nan)
    if r["kind"] == "Charging":
        try: r["soc0"] = first_soc(open(f, "rb").read())
        except Exception: pass
    if r["kind"] == "Driving":
        s = m.get("SOC_pack_bms"); T = m.get("T_pack_bms"); d, t = (np.atleast_1d(np.asarray(getattr(s, k, []), float)) for k in ("data", "t")); ok = np.isfinite(d) & (d > 0) & (d <= 100) if len(d) else np.zeros(0, bool)
        tp = np.atleast_1d(np.asarray(getattr(T, "data", []), float)); r |= dict(n=len(d), valid=ok.mean() if len(d) else 0)
        if ok.any(): j = np.flatnonzero(ok); r |= dict(sec=float(t[-1]), soc0=d[j[0]], soc1=d[j[-1]], t0=float(t[j[0]]), t1=float(t[-1] - t[j[-1]]), socmin=d[ok].min(), socmax=d[ok].max(), jump=float(np.abs(np.diff(d[ok])).max()) if ok.sum() > 1 else 0., tpack=tp[0] if len(tp) else np.nan)
    return r


def capacity(f):
    m = sio.loadmat(f, squeeze_me=True, struct_as_record=False, variable_names=["I_pack_bms", "V_pack_bms", "SOC_pack_bms"]); I, V, S = (m[k] for k in ("I_pack_bms", "V_pack_bms", "SOC_pack_bms")); g = lambda s: (np.asarray(s.t, float), np.asarray(s.data, float))
    (ti, i), (tv, v), (ts, s) = g(I), g(V), g(S); p = i * np.interp(ti, tv, v); q = np.isfinite(p); e = float(np.abs(np.trapezoid(p[q], ti[q]))) / 3.6e6 if hasattr(np, "trapezoid") else float(np.abs(np.trapz(p[q], ti[q]))) / 3.6e6
    return dict(file=os.path.basename(f), soc0=s[0], soc1=s[-1], kwh=e, hours=ti[-1] / 3600, cap=100 * e / (s[-1] - s[0]) if s[-1] - s[0] >= 20 else np.nan)


def trips(r, out):
    r = r.copy(); r["start"] = pd.to_datetime(r.start, format="%Y%m%d_%H%M%S", utc=True); r = r.sort_values("start").reset_index(drop=True); r["end"] = r.start + pd.to_timedelta(r.sec.fillna(0), unit="s"); drv = (r.kind == "Driving").to_numpy(); o = r.odo.to_numpy()
    c = np.flatnonzero(~drv[1:-1]) + 1; a = c[drv[c - 1]]; b = c[drv[c + 1]]; print("odometer of a charge equal to that of the drive before:", round(float(np.mean(o[a - 1] == o[a])), 3), " of the drive after:", round(float(np.mean(o[b + 1] == o[b])), 3))
    AT_END = np.mean(o[a - 1] == o[a]) > np.mean(o[b + 1] == o[b]); print("value belongs to the", "end" if AT_END else "start", "of a file")
    d = np.r_[np.nan, np.diff(o)] if AT_END else np.r_[np.diff(o), np.nan]; r["dist"] = d;
    assert not AT_END; nxt = np.r_[r.soc0.to_numpy()[1:], np.nan]; r["lost"] = (r.soc1 - nxt > 1) | (nxt - r.soc1 > 1)          # SOC at the start of the next file (drive or charge)
    q = r[drv].reset_index().rename(columns={"index": "pos"}); new = (q.start - q.end.shift() > pd.Timedelta(minutes=5)) | (q.soc0 > q.soc1.shift()) | (q.pos != q.pos.shift() + 1); g = q.groupby(new.cumsum())
    t = pd.DataFrame(dict(vehicle="etron", start=g.start.first(), end=g.end.last(), odo=g.dist.sum(min_count=1), odo_na=g.dist.apply(lambda v: v.isna().any()), soc0=g.soc0.first(), soc1=g.soc1.last(), lost=g.lost.any(), parts=g.size(), jump=g.jump.max())); t["min"] = (t.end - t.start).dt.total_seconds() / 60; t["dsoc"] = t.soc0 - t.soc1
    k = ~t.odo_na & t.dsoc.notna(); e = t.dsoc[k & ~t.lost].sum() / 100 * CAP; n = t.odo[k & ~t.lost].sum(); print("kWh per 100 units of the odometer:", round(100 * e / n, 1), "-> unit", "km" if 15 <= 100 * e / n <= 40 else "mile" if 15 <= 100 * e / n / 1.609344 <= 40 else "unclear")
    t["km"] = t.odo * (1 if 15 <= 100 * e / n <= 40 else 1.609344); t["fast"] = t.km / t["min"] * 60 > 130; t["ok"] = k & ~t.lost & ~t.fast & (t.km >= .5) & (t["min"] > 0); t["start"] = t.start.dt.tz_convert("America/Los_Angeles").dt.tz_localize(None); t["end"] = t.end.dt.tz_convert("America/Los_Angeles").dt.tz_localize(None); t.to_csv(out, index=False)
    print("drive files", int(drv.sum()), "trips", len(t), "odometer missing", int(t.odo_na.sum()), "SOC missing", int(t.dsoc.isna().sum()), "SOC of the next file differs by more than 1 pp", int(t.lost.sum()), "other trips above 130 km/h", int((t.fast & ~t.lost & k).sum()), "distance 0", int((k & (t.km < .5)).sum()), "usable", int(t.ok.sum())); u = t[t.ok]; print("km", round(u.km.sum()), u.start.min(), u.start.max(), ">20 km", int((u.km > 20).sum()), ">50", int((u.km > 50).sum()), "SOC rise above 10 pp:", int((u.dsoc < -10).sum()), "rise:", int((u.dsoc < 0).sum())); print(u[["km", "min", "dsoc", "soc0", "parts", "jump"]].describe(percentiles=[.05, .25, .5, .75, .95]).round(2).to_string())


CAP = 98.34


if __name__ == "__main__":
    D, WHAT, OUT = sys.argv[1:4]
    if WHAT == "sessions":
        with ProcessPoolExecutor(4) as X: R = list(X.map(session, sorted(glob.glob(f"{D}/parts/*/*.part")), chunksize=50))
        r = pd.DataFrame(R).sort_values("start"); r.to_csv(OUT, index=False); print(r.groupby("kind").agg(n=("odo", "size"), odo_missing=("odo", lambda v: v.isna().sum()), first=("start", "min"), last=("start", "max")).to_string()); print(r[r.kind == "Driving"][["valid", "sec", "soc0", "soc1", "t0", "t1", "jump", "tpack"]].describe().round(2).to_string())
    if WHAT == "capacity":
        r = pd.DataFrame([capacity(f) for f in sorted(glob.glob(f"{D}/charge_full/*.mat"))]); r.to_csv(OUT, index=False); print(r.round(2).to_string()); print("median of the first five with a rise of 20 pp:", r.cap.dropna()[:5].median())
    if WHAT == "trips": trips(pd.read_csv(f"{os.path.dirname(OUT)}/etron_sessions.csv"), OUT)

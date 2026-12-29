"""Leave-one-platform-out, online evaluation of trip-end SOC forecasts with prediction intervals.
All settings are fixed in PROTOCOL.md before running. Usage: python experiment.py [--quick]
"""
import json, sys, time, warnings
import os
NJ = 2                                                                      # cap parallel workers (low-memory mode)
for v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(v, str(NJ))
import gc
import numpy as np, pandas as pd, lightgbm as lgb, torch
torch.set_num_threads(NJ)
from scipy.optimize import nnls
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from folds import GroupKFold
import events
from sklearn.ensemble import (RandomForestRegressor, ExtraTreesRegressor, GradientBoostingRegressor,
                              HistGradientBoostingRegressor)
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern, WhiteKernel, ConstantKernel
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from xgboost import XGBRegressor
from catboost import CatBoostRegressor
from interpret.glassbox import ExplainableBoostingRegressor
from ngboost import NGBRegressor

warnings.filterwarnings("ignore")
QUICK = "--quick" in sys.argv
# Pre-trip input realism. L0 = original (actual route distance/elevation, ETA = duration x LN(0.10)).
# L1 = route-planner level (main), L2 = stress level. Values fixed before running (see PROTOCOL.md, dev. 10).
INPUTS = next((a.split("=")[1] for a in sys.argv if a.startswith("--inputs=")), "L0")
NOISE = {"L0": dict(d=0.0, eta=0.10, elev=0.0, veh_eta=0.0),
         "L1": dict(d=0.05, eta=0.20, elev=0.15, veh_eta=0.0),
         "L2": dict(d=0.15, eta=0.35, elev=0.30, veh_eta=0.10)}[INPUTS]
ORACLE_CAP = "--oracle-cap" in sys.argv          # sensitivity only: target capacity known from its own data
ALPHA, M0, KAPPA, W, GAMMA, OFF = 0.10, 20, 10, 200, 0.01, 1.0
LGB = dict(n_jobs=2, n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=20, verbose=-1, random_state=0)
OUT = next((a.split("=")[1] for a in sys.argv if a.startswith("--out=")), "results")      # revision E22
TRIPS = next((a.split("=")[1] for a in sys.argv if a.startswith("--trips=")), "data/trips.parquet")

# ---------------------------------------------------------------- data
T = pd.read_parquet(TRIPS)
T = T[T.dsoc.notna()].reset_index(drop=True)
rng = np.random.default_rng(0)
T["eta_min"] = T.duration_min * np.exp(rng.normal(0, NOISE["eta"], len(T)))   # ETA proxy (planner)
if INPUTS != "L0":
    r2 = np.random.default_rng(10)
    vb = {v: np.exp(r2.normal(0, NOISE["veh_eta"])) for v in sorted(T.vehicle_id.unique())}
    T["eta_min"] *= T.vehicle_id.map(vb)                                       # systematic driver-vs-planner bias
    T["dist_km"] = T.dist_km * np.exp(r2.normal(0, NOISE["d"], len(T)))        # planned vs driven route
    T["elev_gain_m"] = T.elev_gain_m * np.exp(r2.normal(0, NOISE["elev"], len(T)))   # map DEM vs measured
    T["elev_loss_m"] = T.elev_loss_m * np.exp(r2.normal(0, NOISE["elev"], len(T)))
def correct(T, minutes=2):
    """Recording errors (PROTOCOL.md, Extensions XI and XII). An SOC of zero at the start or end of a trip is a missing
    reading: take the first or last valid reading if it lies within two minutes, else leave the trip out. Two BMW i3 logs
    contain charging: left out. Applied after the planner noise is drawn, so that every other trip keeps its inputs."""
    T = T.copy()
    i3 = T.platform == "BMW_i3"
    drop = list(T.index[i3 & T.trip_id.astype(str).isin(["TripB04", "TripB09"])])
    T.loc[i3 & (T.trip_id.astype(str) == "TripB14"), "soc_end"] = 34.6         # last row of the log is 0.0, the row 0.1 s before 34.6
    rows = pd.read_parquet("data/eved_ev_phev_rows.parquet", columns=["VehId", "Trip", "Timestamp(ms)", "HV Battery SOC[%]"])
    for i, r in T[(T.soc_start <= 0) | (T.soc_end <= 0)].iterrows():
        g = rows[(rows.VehId == int(r.vehicle_id[4:])) & (rows.Trip == int(r.trip_id))].sort_values("Timestamp(ms)")
        s = g["HV Battery SOC[%]"].to_numpy()
        t = (g["Timestamp(ms)"] - g["Timestamp(ms)"].min()).to_numpy() / 60000
        j = np.flatnonzero(s > 0)
        if not len(j) or (r.soc_start <= 0 and t[j[0]] > minutes) or (r.soc_end <= 0 and t[-1] - t[j[-1]] > minutes):
            drop.append(i)
            continue
        if r.soc_start <= 0:
            T.loc[i, "soc_start"] = s[j[0]]
        if r.soc_end <= 0:
            T.loc[i, "soc_end"] = s[j[-1]]
    T["dsoc"] = T.soc_start - T.soc_end
    return T.drop(index=drop).reset_index(drop=True)


if not os.environ.get("SOC_UNCORRECTED"):                                     # set it to reproduce the first registered runs
    T = correct(T)
cap = (T.batt_energy_kwh.abs() / T.dsoc * 100)[T.dsoc >= 3].groupby(T.platform).median()
# NOTE: for a held-out target platform this platform median is NOT used (it would leak target labels);
# run_fold() replaces it with online_capacity(), which only uses trips completed before the current one.
T["cap_kwh"] = T.platform.map(cap)
T["plan_speed"] = T.dist_km / (T.eta_min / 60)
T["end_time"] = T.start_time + pd.to_timedelta(T.duration_min, unit="min")   # recorded duration, not the planned one: when the outcome is known
h = T.start_time.dt.hour + T.start_time.dt.minute / 60
doy = T.start_time.dt.dayofyear
T["hour_s"], T["hour_c"] = np.sin(2 * np.pi * h / 24), np.cos(2 * np.pi * h / 24)
T["doy_s"], T["doy_c"] = np.sin(2 * np.pi * doy / 365), np.cos(2 * np.pi * doy / 365)
T["block"] = T.vehicle_id + "_" + T.start_time.dt.isocalendar().year.astype(str) + "_" + \
    T.start_time.dt.isocalendar().week.astype(str)
T["y_e"] = T.dsoc * T.cap_kwh / 100                                            # energy, kWh


def physics_kwh(d):
    """Textbook road-load + auxiliary model with fixed generic constants (no fitting)."""
    m, g = d.mass_kg + 80, 9.81
    v, dist = d.plan_speed / 3.6, d.dist_km * 1000
    e = m * g * 0.010 * dist + 0.5 * 1.2 * 0.7 * v ** 2 * dist + m * g * d.elev_gain_m - 0.6 * m * g * d.elev_loss_m
    e_trac = np.maximum(e, 0) / 0.85
    p_aux = 0.3 + 0.08 * np.abs(d.oat_c - 20)                                  # kW, heating/AC
    return (e_trac + p_aux * 1000 * d.eta_min * 60) / 3.6e6


T["e_phys"] = physics_kwh(T)
T["dsoc_phys"] = 100 * T.e_phys / T.cap_kwh
FE = ["dist_km", "eta_min", "plan_speed", "elev_gain_m", "elev_loss_m", "soc_start", "oat_c", "hour_s", "hour_c",
      "doy_s", "doy_c", "is_phev", "mass_kg", "cap_kwh", "speed_limit_mean", "share_sl_high",
      "intersections_per_km", "bus_stops_per_km", "focus_points_per_km", "e_phys"]
FA1 = ["soc_start", "dist_km", "oat_c"]
PLATFORMS = sorted(T.platform.unique())


# ---------------------------------------------------------------- helpers
M_CAP = 0.5      # prior strength of the source capacity, in "full-battery equivalents" of target driving


def online_capacity(Tt, c0):
    """Usable-capacity estimate available before trip n: measured pack energy / SOC drop over the target
    platform's trips that have ended at the departure of trip n (dSOC >= 3 pp), shrunk towards the source prior c0."""
    order, k = events.of(Tt)
    e = Tt.batt_energy_kwh.abs().to_numpy()
    d = Tt.dsoc.to_numpy() / 100
    ok = (Tt.dsoc.to_numpy() >= 3) & np.isfinite(e)
    E = np.r_[0, np.cumsum(np.where(ok, e, 0)[order])][k]
    D = np.r_[0, np.cumsum(np.where(ok, d, 0)[order])][k]
    return (E + M_CAP * c0) / (D + M_CAP)


def prop_layer(p_t, y, cap_t, s_cal, corr=True, use_aci=True):
    """Proposed online calibration layer for ANY point forecaster p_t (dSOC, pp):
    (i) shrunk platform ratio correction learned from the target's past trips,
    (ii) weighted conformal quantile over source scores (total mass M0) + the target's last W scores,
    (iii) optional ACI on the level."""
    n = len(p_t)
    pred, lo, hi = np.zeros(n), np.zeros(n), np.zeros(n)
    a = ALPHA
    order, k = events.events(y); y = np.asarray(y)                            # past = the last W trips that have ended
    ye = y * cap_t / 100
    pe_all = p_t * cap_t / 100
    done = 0
    for i in range(n):
        if use_aci:
            for j in order[done:k[i]]:
                a += GAMMA * (ALPHA - float(not (lo[j] <= y[j] <= hi[j])))
        done = k[i]
        past = order[max(0, done - W):done]
        if corr and len(past):
            mbar = np.mean(np.abs(pe_all[past]))
            ratio = float(np.clip((ye[past].sum() + KAPPA * mbar) / (pe_all[past].sum() + KAPPA * mbar), 0.2, 5.0))
        else:
            ratio = 1.0
        pc = p_t * ratio
        sig = OFF + np.abs(pc)
        st = np.abs(y[past] - pc[past]) / sig[past]
        scores = np.r_[s_cal, st]
        wts = np.r_[np.full(len(s_cal), M0 / len(s_cal)), np.ones(len(st))]
        lev = 1 - (a if use_aci else ALPHA)
        qq = wquantile(scores, wts, min(max(lev, 0.0), 0.999))
        pred[i], lo[i], hi[i] = pc[i], pc[i] - qq * sig[i], pc[i] + qq * sig[i]
    return pred, lo, hi
def wquantile(scores, weights, level, w_test=1.0):
    """Weighted conformal quantile with the test point's mass placed at +inf."""
    o = np.argsort(scores)
    s, w = scores[o], weights[o]
    cw = np.cumsum(w) / (w.sum() + w_test)
    k = np.searchsorted(cw, level)
    return np.inf if k >= len(s) else s[k]


def cquantile(scores, level):
    n = len(scores)
    return np.inf if n == 0 else np.quantile(scores, min(1.0, np.ceil((n + 1) * level) / n), method="higher")


def metrics(y, pred, lo, hi):
    a = ALPHA
    lo, hi = np.clip(lo, -10, 100), np.clip(hi, -10, 100)                    # physical range, all methods
    cover = (y >= lo) & (y <= hi)
    wid = hi - lo
    wink = wid + 2 / a * (lo - y) * (y < lo) + 2 / a * (y - hi) * (y > hi)
    return dict(mae=np.mean(np.abs(y - pred)), rmse=np.sqrt(np.mean((y - pred) ** 2)), picp=cover.mean(),
                mpiw=np.mean(np.minimum(wid, 200)), winkler=np.mean(np.minimum(wink, 2000)),
                upper_miss=np.mean(y > hi))


def trip_curve(y, pred, lo, hi):
    wid = hi - lo
    wink = np.minimum(wid + 2 / ALPHA * ((lo - y) * (y < lo) + (y - hi) * (y > hi)), 2000)
    return dict(cover=((y >= lo) & (y <= hi)).astype(int).tolist(), width=np.minimum(wid, 200).tolist(),
                upper=(y > hi).astype(int).tolist(), err=np.abs(y - pred).tolist(), wink=wink.tolist())


def split_source(S):
    blocks = S.block.unique()
    r = np.random.default_rng(1).permutation(blocks)
    cal = set(r[: int(0.25 * len(r))])
    m = S.block.isin(cal).to_numpy()
    return S[~m], S[m]


# ---------------------------------------------------------------- point models
def fit_prop(S):
    m = lgb.LGBMRegressor(**LGB).fit(S[FE], S.y_e - S.e_phys)
    return lambda d: 100 * (d.e_phys + m.predict(d[FE])) / d.cap_kwh, m


def a1_learners():
    L = dict(RF=RandomForestRegressor(300, min_samples_leaf=3, random_state=0, n_jobs=NJ),
             ET=ExtraTreesRegressor(300, min_samples_leaf=3, random_state=0, n_jobs=NJ),
             GB=GradientBoostingRegressor(random_state=0), HGB=HistGradientBoostingRegressor(random_state=0),
             GPR=make_pipeline(StandardScaler(), GaussianProcessRegressor(
                 ConstantKernel() * Matern(nu=1.5) + WhiteKernel(), normalize_y=True, random_state=0)),
             MLP=make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=2000, early_stopping=True,
                                                              random_state=0)),
             XGB=XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, random_state=0, n_jobs=NJ),
             CAT=CatBoostRegressor(iterations=500, depth=6, verbose=0, random_seed=0, thread_count=NJ,
                                   allow_writing_files=False),
             EBM=ExplainableBoostingRegressor(random_state=0, interactions=0),
             NGB=NGBRegressor(verbose=False, random_state=0))
    if QUICK:
        L = {k: L[k] for k in ("RF", "ET", "HGB")}
    return L


def fit_a1(S, feats):
    X, y = S[feats].fillna(S[feats].median()), S.dsoc.to_numpy()
    med = S[feats].median()
    gk = GroupKFold(5)
    oof = np.zeros((len(S), len(a1_learners())))
    for tr, va in gk.split(X, y, S.block):
        for j, (k, mdl) in enumerate(a1_learners().items()):
            oof[va, j] = mdl.fit(X.iloc[tr], y[tr]).predict(X.iloc[va])
    wts, _ = nnls(oof, y)
    wts = wts / wts.sum()
    fitted = [mdl.fit(X, y) for mdl in a1_learners().values()]

    def predict(d):
        Xd = d[feats].fillna(med)
        P = np.column_stack([f.predict(Xd) for f in fitted])
        p = np.clip(P @ wts, 0, d.soc_start.to_numpy())                       # physics constraint
        return p, np.maximum(P.std(1), 0.25)
    return predict


class QRNN(torch.nn.Module):
    def __init__(self, n):
        super().__init__()
        self.body = torch.nn.Sequential(torch.nn.Linear(n, 64), torch.nn.ReLU(), torch.nn.Linear(64, 32), torch.nn.ReLU())
        self.head = torch.nn.Linear(32, 3)

    def forward(self, x):
        return self.head(self.body(x))


TAUS = torch.tensor([ALPHA / 2, 0.5, 1 - ALPHA / 2])


def pinball(pred, y):
    e = y[:, None] - pred
    return torch.mean(torch.maximum(TAUS * e, (TAUS - 1) * e))


def _b3_train(S, seed, lr=1e-3, wd=0.0, max_ep=500, patience=20):
    """Offline QRNN training with early stopping on held-out source vehicle-week blocks."""
    torch.manual_seed(seed)
    med = S[FE].median()
    sc = StandardScaler().fit(S[FE].fillna(med))
    tr_df, va_df = split_source(S)
    X = torch.tensor(sc.transform(tr_df[FE].fillna(med)), dtype=torch.float32)
    y = torch.tensor(tr_df.y_e.to_numpy(), dtype=torch.float32)
    Xv = torch.tensor(sc.transform(va_df[FE].fillna(med)), dtype=torch.float32)
    yv = torch.tensor(va_df.y_e.to_numpy(), dtype=torch.float32)
    net = QRNN(X.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr, weight_decay=wd)
    best, best_state, bad = np.inf, None, 0
    for ep in range(max_ep):
        net.train()
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 128):
            b = perm[i:i + 128]
            opt.zero_grad(); pinball(net(X[b]), y[b]).backward(); opt.step()
        with torch.no_grad():
            v = pinball(net(Xv), yv).item()
        if v < best - 1e-5:
            best, best_state, bad = v, {k: t.clone() for k, t in net.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= patience:
                break
    net.load_state_dict(best_state)
    return net, sc, med, best


def _b3_online(net, sc, med, Tt, lr, steps):
    """Forecast at each departure, update of the last hidden layer at each arrival (events.py). Needs start_time and end_time."""
    import copy
    net = copy.deepcopy(net)
    Xt = torch.tensor(sc.transform(Tt[FE].fillna(med)), dtype=torch.float32)
    yt = torch.tensor(Tt.y_e.to_numpy(), dtype=torch.float32)
    sgd = torch.optim.SGD(net.body[2].parameters(), lr=lr)                   # last hidden layer only
    out = np.zeros((len(Tt), 3))

    def depart(n):
        with torch.no_grad():
            out[n] = np.sort(net(Xt[n:n + 1]).numpy()[0])

    def arrive(n):
        for _ in range(steps):
            sgd.zero_grad(); pinball(net(Xt[n:n + 1]), yt[n:n + 1]).backward(); sgd.step()
    events.replay(*events.of(Tt), depart, arrive)
    return out * 100 / Tt.cap_kwh.to_numpy()[:, None]                         # lo, median, hi in dSOC


ONLINE_GRID = [(lr, st) for lr in (1e-4, 1e-3, 1e-2) for st in (1, 5)]
OFFLINE_GRID = [(lr, wd) for lr in (1e-3, 3e-3) for wd in (0.0, 1e-4)]


def tune_b3(S):
    """All tuning uses source data only. Offline lr/weight decay: validation pinball loss.
    Online lr/steps: inner leave-one-source-platform-out, simulated online stream, mean Winkler."""
    if not os.environ.get("SOC_RETUNE"):                                      # settings chosen in the registered runs
        key = "|".join([INPUTS, os.path.basename(TRIPS)[:-8], "full" if "elev_gain_m" in FE else "reduced", ",".join(sorted(S.platform.unique()))])
        return tuple(tuple(v) for v in json.load(open("tuned_settings.json"))[key])
    offline = min(OFFLINE_GRID, key=lambda g: _b3_train(S, 0, *g)[3])
    scores = {g: [] for g in ONLINE_GRID}
    for p in sorted(S.platform.unique()):
        Si, Ti = S[S.platform != p], S[S.platform == p].sort_values("start_time").reset_index(drop=True)
        net, sc, med, _ = _b3_train(Si, 0, *offline)
        for g in ONLINE_GRID:
            o = _b3_online(net, sc, med, Ti, *g)
            scores[g].append(metrics(Ti.dsoc.to_numpy(), o[:, 1], o[:, 0], o[:, 2])["winkler"])
    online = min(ONLINE_GRID, key=lambda g: np.mean(scores[g]))
    return offline, online


def run_b3(S, Tt, seed, cfg=None):
    """Global QRNN on energy (early-stopped), then online SGD on the last hidden layer when a target trip has ended."""
    offline, online = cfg if cfg else (OFFLINE_GRID[0], (1e-3, 5))
    net, sc, med, _ = _b3_train(S, seed, *offline)
    return _b3_online(net, sc, med, Tt, *online)


# ---------------------------------------------------------------- one fold
def run_fold(target):
    S_all, Tt = T[T.platform != target], T[T.platform == target].sort_values("start_time").reset_index(drop=True)
    if not ORACLE_CAP:                                                        # no target-label leakage
        c0 = float(np.median(cap.drop(target)))
        Tt = Tt.copy()
        Tt["cap_kwh"] = online_capacity(Tt, c0)
        Tt["dsoc_phys"] = 100 * Tt.e_phys / Tt.cap_kwh
        Tt["y_e"] = Tt.dsoc * Tt.cap_kwh / 100
    S_fit, S_cal = split_source(S_all)
    order, kk = events.of(Tt)
    y = Tt.dsoc.to_numpy()
    y_ev = events.Stream(y, order, kk)
    res, curves = {}, {}

    def add(name, pred, lo, hi):
        lo, hi = np.clip(lo, -10, 100), np.clip(hi, -10, 100)
        res[name] = metrics(y, pred, lo, hi)
        curves[name] = trip_curve(y, pred, lo, hi)

    # B0
    beta = np.sum(S_all.dist_km * S_all.dsoc) / np.sum(S_all.dist_km ** 2)
    for nm, p in (("B0_persistence", np.zeros(len(y))), ("B0_distance_rate", beta * Tt.dist_km.to_numpy()),
                  ("B0_physics", Tt.dsoc_phys.to_numpy())):
        add(nm, p, p, p)

    # our point model: trained on ALL source trips; source conformity scores are out-of-fold
    # (5-fold GroupKFold over vehicle-week blocks, i.e. CV+-style cross-conformal)
    pf, _ = fit_prop(S_all)
    p_t = pf(Tt).to_numpy()
    p_cal = np.zeros(len(S_all))
    for tr, va in GroupKFold(5).split(S_all, groups=S_all.block):
        f_k, _ = fit_prop(S_all.iloc[tr])
        p_cal[va] = f_k(S_all.iloc[va]).to_numpy()
    S_cal = S_all
    sig_cal, sig_t = OFF + np.abs(p_cal), OFF + np.abs(p_t)
    s_cal = np.abs(S_cal.dsoc.to_numpy() - p_cal) / sig_cal

    # SCP (source calibrated)
    q = cquantile(s_cal, 1 - ALPHA)
    add("SCP", p_t, p_t - q * sig_t, p_t + q * sig_t)

    # CQR (source calibrated) with LightGBM quantile models on the physics residual
    qm = {a: lgb.LGBMRegressor(objective="quantile", alpha=a, **LGB).fit(S_fit[FE], S_fit.y_e - S_fit.e_phys)
          for a in (ALPHA / 2, 1 - ALPHA / 2)}
    def qpred(d, a): return 100 * (d.e_phys + qm[a].predict(d[FE])) / d.cap_kwh
    S_q = split_source(S_all)[1]                                              # held-out 25 % blocks
    lo_c, hi_c = qpred(S_q, ALPHA / 2).to_numpy(), qpred(S_q, 1 - ALPHA / 2).to_numpy()
    e_cqr = np.maximum(lo_c - S_q.dsoc.to_numpy(), S_q.dsoc.to_numpy() - hi_c)
    qc = cquantile(e_cqr, 1 - ALPHA)
    add("CQR", p_t, qpred(Tt, ALPHA / 2).to_numpy() - qc, qpred(Tt, 1 - ALPHA / 2).to_numpy() + qc)

    # online methods
    n = len(Tt)
    FW = [f for f in FE if f not in ("is_phev", "mass_kg", "cap_kwh")]      # platform constants make the
    Xs = S_cal[FW].fillna(S_all[FW].median()).to_numpy()                       # density ratio degenerate
    Xt = Tt[FW].fillna(S_all[FW].median()).to_numpy()
    scx = StandardScaler().fit(np.vstack([Xs, Xt]))
    lo = {k: np.zeros(n) for k in ("WCP", "ACI", "RECAL")}
    hi = {k: np.zeros(n) for k in lo}
    pp = {k: p_t.copy() for k in lo}
    a_aci = ALPHA
    w_ratio = np.ones(len(s_cal)); w_test = 1.0
    done = 0
    for i in range(n):
        for j in order[done:kk[i]]:                                            # outcomes known at this departure
            a_aci += GAMMA * (ALPHA - float(not (lo["ACI"][j] <= y[j] <= hi["ACI"][j])))
        done = kk[i]
        past = order[max(0, done - W):done]
        # WCP: refit the density-ratio classifier every 10 trips on target features seen so far
        if i >= 5 and (i % 10 == 0 or i == 5):
            clf = LogisticRegression(max_iter=2000, C=1.0).fit(
                scx.transform(np.vstack([Xs, Xt[: i + 1]])), np.r_[np.zeros(len(Xs)), np.ones(i + 1)])
            pr = clf.predict_proba(scx.transform(Xs))[:, 1]
            w_ratio = pr / (1 - pr)
            clf_t = clf
        if i >= 5:
            pt = clf_t.predict_proba(scx.transform(Xt[i:i + 1]))[0, 1]; w_test = pt / (1 - pt)
            qw = wquantile(s_cal, w_ratio, 1 - ALPHA, w_test)
        else:
            qw = q
        lo["WCP"][i], hi["WCP"][i] = p_t[i] - qw * sig_t[i], p_t[i] + qw * sig_t[i]
        # ACI on SCP
        qa = cquantile(s_cal, min(1.0, max(0.0, 1 - a_aci))) if a_aci > 0 else 1e3
        lo["ACI"][i], hi["ACI"][i] = p_t[i] - qa * sig_t[i], p_t[i] + qa * sig_t[i]
        # RECAL: target-only scores of the last W trips (source SCP until 9 target trips exist)
        st_past = np.abs(y[past] - p_t[past]) / sig_t[past]
        qr = cquantile(st_past, 1 - ALPHA) if len(past) >= 9 else q
        lo["RECAL"][i], hi["RECAL"][i] = p_t[i] - qr * sig_t[i], p_t[i] + qr * sig_t[i]
    for k in lo:
        add(k, pp[k], lo[k], hi[k])
    cap_t = Tt.cap_kwh.to_numpy()
    for k, corr, aci in (("PROP", True, True), ("PROP_noACI", True, False), ("PROP_noCorr", False, True)):
        add(k, *prop_layer(p_t, y_ev, cap_t, s_cal, corr, aci))

    # B1 and B1+ (stacking + normalised split conformal, source calibrated)
    for nm, feats in (("B1_stacking_A1feats", FA1), ("B1plus_stacking_ourfeats", FE)) if "--no-stack" not in sys.argv else ():
        f = fit_a1(S_fit, feats)
        pc_, sc_ = f(S_q)
        qn = cquantile(np.abs(S_q.dsoc.to_numpy() - pc_) / sc_, 1 - ALPHA)
        pt_, st_ = f(Tt)
        add(nm, pt_, pt_ - qn * st_, pt_ + qn * st_)

    # B3 online QRNN (3 seeds; metrics averaged)
    cfg = tune_b3(S_all)
    print(f"  B3 tuned config {target}: offline(lr, wd)={cfg[0]} online(lr, steps)={cfg[1]}", flush=True)
    outs = [run_b3(S_all, Tt, s, cfg) for s in range(1 if QUICK else 3)]
    ms = [metrics(y, o[:, 1], o[:, 0], o[:, 2]) for o in outs]
    res["B3_online_QRNN"] = {k: float(np.mean([m[k] for m in ms])) for k in ms[0]}
    o = outs[0]
    curves["B3_online_QRNN"] = trip_curve(y, o[:, 1], np.clip(o[:, 0], -10, 100), np.clip(o[:, 2], -10, 100))

    # PROP calibration layer on top of the tuned B3 forecaster (its online median as point forecast).
    # Source scores: out-of-fold offline B3 medians (5-fold GroupKFold, tuned offline config, seed 0).
    pb_cal = np.zeros(len(S_all))
    for tr, va in GroupKFold(5).split(S_all, groups=S_all.block):
        net, sc_, med_, _ = _b3_train(S_all.iloc[tr], 0, *cfg[0])
        Sv = S_all.iloc[va]
        with torch.no_grad():
            qv = net(torch.tensor(sc_.transform(Sv[FE].fillna(med_)), dtype=torch.float32)).numpy()
        pb_cal[va] = np.sort(qv, 1)[:, 1] * 100 / Sv.cap_kwh.to_numpy()
    sb_cal = np.abs(S_all.dsoc.to_numpy() - pb_cal) / (OFF + np.abs(pb_cal))
    for k, corr in (("B3+PROPcal", True), ("B3+PROPcal_noCorr", False)):
        rs = [prop_layer(oo[:, 1], y_ev, cap_t, sb_cal, corr, True) for oo in outs]
        ms = [metrics(y, *r_) for r_ in rs]
        res[k] = {kk: float(np.mean([m[kk] for m in ms])) for kk in ms[0]}
        curves[k] = trip_curve(y, *rs[0])
    return res, curves, Tt[["vehicle_id", "block", "dsoc", "dist_km"]].to_dict("list")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    tag = ("_quick" if QUICK else "") + ("" if INPUTS == "L0" else f"_{INPUTS}")
    part = f"{OUT}/partial{tag}"
    os.makedirs(part, exist_ok=True)
    only = next((a.split("=")[1] for a in sys.argv if a.startswith("--only=")), None)     # one type per process
    for tgt in PLATFORMS if not only else [only]:                            # resumable: one file per platform
        f = f"{part}/{tgt}.json"
        if os.path.exists(f):
            print(f"{tgt}: already done, skipping", flush=True)
            continue
        t0 = time.time()
        r, c, meta = run_fold(tgt)
        json.dump(dict(res=r, curves=c, meta=meta), open(f, "w"))
        print(f"{tgt}: {time.time() - t0:.0f}s", flush=True)
        print(pd.DataFrame(r).T[["mae", "picp", "mpiw", "winkler", "upper_miss"]].round(3).to_string(), flush=True)
        del r, c, meta
        gc.collect()
    if only: sys.exit()
    allres, allcurves = {}, {}
    for tgt in PLATFORMS:
        d = json.load(open(f"{part}/{tgt}.json"))
        allres[tgt], allcurves[tgt] = d["res"], dict(curves=d["curves"], meta=d["meta"])
    json.dump(allres, open(f"{OUT}/lopo_metrics{tag}.json", "w"), indent=1)
    json.dump(allcurves, open(f"{OUT}/lopo_curves{tag}.json", "w"))
    M = pd.concat({k: pd.DataFrame(v).T for k, v in allres.items()})
    macro = M.groupby(level=1).mean(numeric_only=True)
    print("\nMACRO over platforms\n", macro[["mae", "picp", "mpiw", "winkler", "upper_miss"]].round(3).to_string())
    macro.to_csv(f"{OUT}/lopo_macro{tag}.csv")

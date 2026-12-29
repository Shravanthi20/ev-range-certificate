"""Pre-registered extensions (PROTOCOL.md, 'Extensions'): tail-wise online CQR mixture (E1/E1b) on the tuned
A3/B3 forecaster, federated A3 (E2). Usage: python extensions.py --inputs=L1   (resumable per platform)."""
import copy, gc, json, os, sys, time
import numpy as np, pandas as pd, torch
from folds import GroupKFold
from sklearn.preprocessing import StandardScaler
import experiment as E
import events

ALPHA, M0, W, GAMMA = E.ALPHA, E.M0, E.W, E.GAMMA
SEEDS = (0, 1, 2)
tag = f"_{E.INPUTS}"
PART = f"{E.OUT}/ext_partial{tag}"


# ------------------------------------------------------------------ calibration layers
def _wq(src, tgt, level):
    s = np.r_[src, tgt]
    w = np.r_[np.full(len(src), M0 / len(src)), np.ones(len(tgt))]
    return E.wquantile(s, w, min(max(level, 0.0), 0.999))


LOW_LEVEL_EVENTS = [0]          # count of ACI levels <= 0 (theorem convention: empty half-interval => miss)


def _level_q(src, tgt, a):
    if 1 - a <= 0:
        LOW_LEVEL_EVENTS[0] += 1
        return -1e3
    return _wq(src, tgt, 1 - a)


def band(oat):
    return np.digitize(np.asarray(oat, float), [5.0000001, 20.0000001])  # <=5, (5,20], >20 deg C


def tcqr_group(lo_b, hi_b, y, src_lo, src_hi, g_src, g_tgt):
    """Group-conditional tail-wise calibration: per temperature band, own source/target scores and own ACI."""
    n = len(y)
    lo, hi = np.zeros(n), np.zeros(n)
    a_lo, a_hi = {g: ALPHA / 2 for g in range(3)}, {g: ALPHA / 2 for g in range(3)}
    hist = {g: [] for g in range(3)}
    order, k = events.events(y); y = np.asarray(y)

    def depart(i):
        g = int(g_tgt[i])
        past = hist[g][-W:]
        t_lo, t_hi = lo_b[past] - y[past], y[past] - hi_b[past]
        ss = g_src == g
        if ss.sum() < 10:                                   # too few source scores in this band: use all
            ss = np.ones(len(g_src), bool)
        cl = min(_level_q(src_lo[ss], t_lo, a_lo[g]), 1e3)
        ch = min(_level_q(src_hi[ss], t_hi, a_hi[g]), 1e3)
        lo[i], hi[i] = lo_b[i] - cl, hi_b[i] + ch

    def arrive(i):
        g = int(g_tgt[i])
        a_hi[g] += GAMMA * (ALPHA / 2 - float(y[i] > hi[i]))
        a_lo[g] += GAMMA * (ALPHA / 2 - float(y[i] < lo[i]))
        hist[g].append(i)
    events.replay(order, k, depart, arrive)
    return lo, hi


def tcqr(lo_b, hi_b, y, src_lo, src_hi, two_tail=True):
    """Online CQR-mixture calibration of a quantile forecaster's band [lo_b, hi_b].
    two_tail=True: separate exceedance scores, quantiles and ACI per tail (target alpha/2 each)."""
    n = len(y)
    lo, hi, c_lo, c_hi = (np.zeros(n) for _ in range(4))
    a_lo = a_hi = ALPHA / 2
    a = ALPHA
    src_max = np.maximum(src_lo, src_hi)
    order, k = events.events(y); y = np.asarray(y)
    done = 0
    for i in range(n):
        for j in order[done:k[i]]:                                             # outcomes known at this departure
            if two_tail:
                a_hi += GAMMA * (ALPHA / 2 - float(y[j] > hi[j]))
                a_lo += GAMMA * (ALPHA / 2 - float(y[j] < lo[j]))
            else:
                a += GAMMA * (ALPHA - float(not lo[j] <= y[j] <= hi[j]))
        done = k[i]
        past = order[max(0, done - W):done]
        t_lo, t_hi = lo_b[past] - y[past], y[past] - hi_b[past]
        if two_tail:
            c_lo[i] = _level_q(src_lo, t_lo, a_lo)
            c_hi[i] = _level_q(src_hi, t_hi, a_hi)
        else:
            c_lo[i] = c_hi[i] = _wq(src_max, np.maximum(t_lo, t_hi), 1 - a)
        c_lo[i], c_hi[i] = min(c_lo[i], 1e3), min(c_hi[i], 1e3)
        lo[i], hi[i] = lo_b[i] - c_lo[i], hi_b[i] + c_hi[i]
    return lo, hi, c_lo, c_hi


def _quantiles(net, sc, med, D):
    with torch.no_grad():
        q = net(torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32)).numpy()
    return np.sort(q, 1) * 100 / D.cap_kwh.to_numpy()[:, None]


# ------------------------------------------------------------------ federated A3
def fl_train(S, seed, lr, wd, max_rounds=150, local_ep=2, patience=10):
    """FedAvg over source platforms (clients). Feature scaling from federated first/second moments."""
    torch.manual_seed(seed)
    med = S[E.FE].median()          # per-feature medians for imputation (shareable summary statistics)
    sc = StandardScaler().fit(S[E.FE].fillna(med))   # equals pooled mean/var -> computable federatedly
    clients = []
    for p, Sp in S.groupby("platform"):
        tr, va = E.split_source(Sp)
        f = lambda D: (torch.tensor(sc.transform(D[E.FE].fillna(med)), dtype=torch.float32),
                       torch.tensor(D.y_e.to_numpy(), dtype=torch.float32))
        clients.append((f(tr), f(va), va))
    g = E.QRNN(len(E.FE))
    best, best_state, bad = np.inf, None, 0
    ntot = sum(len(c[0][0]) for c in clients)
    for r in range(max_rounds):
        states, ws = [], []
        for (X, y), _, _ in clients:
            loc = copy.deepcopy(g)
            opt = torch.optim.Adam(loc.parameters(), lr, weight_decay=wd)
            for _ in range(local_ep):
                perm = torch.randperm(len(X))
                for i in range(0, len(X), 128):
                    b = perm[i:i + 128]
                    opt.zero_grad(); E.pinball(loc(X[b]), y[b]).backward(); opt.step()
            states.append(loc.state_dict()); ws.append(len(X) / ntot)
        g.load_state_dict({k: sum(w * s[k] for w, s in zip(ws, states)) for k in states[0]})
        with torch.no_grad():
            v = sum(E.pinball(g(Xv), yv).item() * len(Xv) for _, (Xv, yv), _ in clients) / \
                sum(len(c[1][0]) for c in clients)
        if v < best - 1e-5:
            best, best_state, bad = v, copy.deepcopy(g.state_dict()), 0
        else:
            bad += 1
            if bad >= patience:
                break
    g.load_state_dict(best_state)
    va_all = pd.concat([c[2] for c in clients])
    return g, sc, med, va_all, r + 1


# ------------------------------------------------------------------ physics scale and stress test
def phys_sigma(D):
    """E6: 1 + SOC share (pp) of the two most uncertain physics terms (HVAC/aux load, climbing energy)."""
    e_aux = (0.3 + 0.08 * np.abs(D.oat_c - 20)) * D.eta_min / 60                      # kWh
    e_grade = (D.mass_kg + 80) * 9.81 * D.elev_gain_m / 0.85 / 3.6e6                   # kWh
    return (1 + 100 * (e_aux + e_grade) / D.cap_kwh).to_numpy()


STRESS = 1.20


def stressed(Tt):
    """E8: the platform's most-used vehicle consumes 20 % more from its median trip onward (synthetic)."""
    v = Tt.vehicle_id.value_counts().idxmax()
    idx = np.where(Tt.vehicle_id.to_numpy() == v)[0]
    chg = idx[len(idx) // 2:]
    Ts = Tt.copy()
    for c in ("dsoc", "batt_energy_kwh"):
        Ts.loc[chg, c] = Ts.loc[chg, c] * STRESS
    Ts["soc_end"] = Ts.soc_start - Ts.dsoc
    return Ts, v, int(chg[0])


def prep_target(Tt, c0):
    Tt = Tt.copy()
    Tt["cap_kwh"] = E.online_capacity(Tt, c0)
    Tt["dsoc_phys"] = 100 * Tt.e_phys / Tt.cap_kwh
    Tt["y_e"] = Tt.dsoc * Tt.cap_kwh / 100
    return Tt


# ------------------------------------------------------------------ one fold
def run(target):
    S = E.T[E.T.platform != target]
    Tt = E.T[E.T.platform == target].sort_values("start_time").reset_index(drop=True)
    c0 = float(np.median(E.cap.drop(target)))
    Ts, s_vehicle, s_start = stressed(Tt)
    Tt, Ts = prep_target(Tt, c0), prep_target(Ts, c0)
    ev = events.of(Tt)
    y = events.Stream(Tt.dsoc.to_numpy(), *ev)
    cap_t = Tt.cap_kwh.to_numpy()
    cfg = E.tune_b3(S)
    LOW_LEVEL_EVENTS[0] = 0

    # source out-of-fold quantiles of the centrally trained forecaster
    q_src = np.zeros((len(S), 3))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        net, sc, med, _ = E._b3_train(S.iloc[tr], 0, *cfg[0])
        q_src[va] = _quantiles(net, sc, med, S.iloc[va])
    ys = S.dsoc.to_numpy()
    src_lo, src_hi = q_src[:, 0] - ys, ys - q_src[:, 2]
    s_med = np.abs(ys - q_src[:, 1]) / (E.OFF + np.abs(q_src[:, 1]))

    runs = {k: [] for k in ("B3_online_QRNN", "B3+PROPcal_noCorr", "B3+CQRmix", "B3+TCQR", "B3+TCQR-G",
                            "FL-B3", "FL-B3+TCQR", "FL-B3+TCQR-G")}
    g_src, g_tgt = band(S.oat_c), band(Tt.oat_c)
    extra = {}
    raw = dict(y=np.asarray(y), order=ev[0], ended=ev[1], y_stress=Ts.dsoc.to_numpy(), src_lo=src_lo, src_hi=src_hi, sig_src=phys_sigma(S), g_src=g_src,
               sig_t=phys_sigma(Tt), sig_ts=phys_sigma(Ts), g_t=g_tgt, veh=Tt.vehicle_id.to_numpy().astype(str),
               soc_start=Tt.soc_start.to_numpy(), stress_vehicle=s_vehicle, stress_start=s_start)
    for sd in SEEDS:
        net, sc0, med0, _ = E._b3_train(S, sd, *cfg[0])                 # identical to E.run_b3(S, Tt, sd, cfg)
        o = E._b3_online(net, sc0, med0, Tt, *cfg[1])
        raw[f"o_{sd}"] = o
        raw[f"o_stress_{sd}"] = E._b3_online(net, sc0, med0, Ts, *cfg[1])
        runs["B3_online_QRNN"].append((o[:, 1], o[:, 0], o[:, 2]))
        runs["B3+PROPcal_noCorr"].append(E.prop_layer(o[:, 1], y, cap_t, s_med, False, True))
        lo, hi, _, _ = tcqr(o[:, 0], o[:, 2], y, src_lo, src_hi, two_tail=False)
        runs["B3+CQRmix"].append((o[:, 1], lo, hi))
        lo, hi, cl, ch = tcqr(o[:, 0], o[:, 2], y, src_lo, src_hi, two_tail=True)
        runs["B3+TCQR"].append((o[:, 1], lo, hi))
        lo, hi = tcqr_group(o[:, 0], o[:, 2], y, src_lo, src_hi, g_src, g_tgt)
        runs["B3+TCQR-G"].append((o[:, 1], lo, hi))
        if sd == 0:
            extra["tcqr_c_lo"], extra["tcqr_c_hi"] = cl.tolist(), ch.tolist()
        # federated
        g, sc, med, va_all, n_rounds = fl_train(S, sd, *cfg[0])
        qv = _quantiles(g, sc, med, va_all)
        yv = va_all.dsoc.to_numpy()
        of = E._b3_online(g, sc, med, Tt, *cfg[1])
        raw[f"of_{sd}"] = of
        raw[f"fl_src_lo_{sd}"], raw[f"fl_src_hi_{sd}"] = qv[:, 0] - yv, yv - qv[:, 2]
        raw[f"fl_sig_src_{sd}"], raw[f"fl_g_src_{sd}"] = phys_sigma(va_all), band(va_all.oat_c)
        runs["FL-B3"].append((of[:, 1], of[:, 0], of[:, 2]))
        lo, hi, _, _ = tcqr(of[:, 0], of[:, 2], y, qv[:, 0] - yv, yv - qv[:, 2], two_tail=True)
        runs["FL-B3+TCQR"].append((of[:, 1], lo, hi))
        sl, sh = qv[:, 0] - yv, yv - qv[:, 2]
        lo, hi = tcqr_group(of[:, 0], of[:, 2], y, sl, sh, band(va_all.oat_c), g_tgt)
        runs["FL-B3+TCQR-G"].append((of[:, 1], lo, hi))
        extra.setdefault("fl_rounds", []).append(n_rounds)
    res, curves = {}, {}
    for k, rs in runs.items():
        ms = [E.metrics(y, *r) for r in rs]
        res[k] = {m: float(np.mean([x[m] for x in ms])) for m in ms[0]}
        p, lo, hi = rs[0]
        lo, hi = np.clip(lo, -10, 100), np.clip(hi, -10, 100)
        curves[k] = E.trip_curve(y, p, lo, hi)
        curves[k]["lo"], curves[k]["hi"] = lo.tolist(), hi.tolist()
    extra["low_level_events"] = LOW_LEVEL_EVENTS[0]
    meta = Tt[["vehicle_id", "block", "dsoc", "dist_km", "oat_c", "soc_start"]].to_dict("list")
    np.savez_compressed(f"{PART}/{target}_raw.npz", **raw)
    return dict(res=res, curves=curves, meta=meta, extra=extra, cfg=str(cfg))


if __name__ == "__main__":
    os.makedirs(PART, exist_ok=True)
    for tgt in E.PLATFORMS:
        f = f"{PART}/{tgt}.json"
        if os.path.exists(f):
            print(tgt, "already done"); continue
        t0 = time.time()
        d = run(tgt)
        json.dump(d, open(f, "w"))
        print(f"{tgt}: {time.time() - t0:.0f}s rounds={d['extra']['fl_rounds']}", flush=True)
        print(pd.DataFrame(d["res"]).T[["mae", "picp", "mpiw", "winkler", "upper_miss"]].round(3).to_string(),
              flush=True)
        del d; gc.collect()

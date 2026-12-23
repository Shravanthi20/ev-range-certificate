"""XAI analysis (no effect on any metric). Usage: python xai.py --inputs=L1
1. TreeSHAP of the LightGBM residual point model (source fit of each fold) on the held-out platform's trips.
2. TreeSHAP of a 'risk' model: LightGBM on source out-of-fold signed residuals (y - p > 0 means the forecast
   under-estimated consumption, i.e. stranding direction), explained on the held-out trips.
3. Trajectory of the tail-wise calibration offsets c_hi over the target stream (from extensions.py results).
"""
import json, os
import numpy as np, pandas as pd, lightgbm as lgb, shap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import GroupKFold
import experiment as E

FIG = f"{E.OUT}/fig"
os.makedirs(FIG, exist_ok=True)
tag = f"_{E.INPUTS}"
BLUE, TXT, TXT2 = "#257de0", "#191919", "#666666"
NICE = {"dist_km": "planned distance", "eta_min": "planned duration", "plan_speed": "planned speed",
        "elev_gain_m": "elevation gain", "elev_loss_m": "elevation loss", "soc_start": "start SOC",
        "oat_c": "outside temp.", "hour_s": "hour (sin)", "hour_c": "hour (cos)", "doy_s": "season (sin)",
        "doy_c": "season (cos)", "is_phev": "PHEV flag", "mass_kg": "vehicle mass", "cap_kwh": "capacity est.",
        "speed_limit_mean": "mean speed limit", "share_sl_high": "share >=88 km/h",
        "intersections_per_km": "intersections/km", "bus_stops_per_km": "bus stops/km",
        "focus_points_per_km": "focus points/km", "e_phys": "physics energy"}

point, risk = {}, {}
for tgt in E.PLATFORMS:
    S = E.T[E.T.platform != tgt]
    Tt = E.T[E.T.platform == tgt].sort_values("start_time").reset_index(drop=True).copy()
    Tt["cap_kwh"] = E.online_capacity(Tt, float(np.median(E.cap.drop(tgt))))
    _, m = E.fit_prop(S)
    sv = shap.TreeExplainer(m).shap_values(Tt[E.FE])
    point[tgt] = pd.Series(np.abs(sv).mean(0), index=E.FE)
    oof = np.zeros(len(S))
    for tr, va in GroupKFold(5).split(S, groups=S.block):
        f, _ = E.fit_prop(S.iloc[tr])
        oof[va] = f(S.iloc[va]).to_numpy()
    rm = lgb.LGBMRegressor(**E.LGB).fit(S[E.FE], S.dsoc.to_numpy() - oof)
    risk[tgt] = pd.Series(np.abs(shap.TreeExplainer(rm).shap_values(Tt[E.FE])).mean(0), index=E.FE)
    print(tgt, "done", flush=True)

P, R = pd.DataFrame(point), pd.DataFrame(risk)
P.to_csv(f"{E.OUT}/xai_point_shap{tag}.csv"); R.to_csv(f"{E.OUT}/xai_risk_shap{tag}.csv")


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#cccccc")
    ax.tick_params(colors=TXT2, labelsize=8)


def heat(D, title, fn):
    D = D.loc[D.mean(1).sort_values(ascending=False).index[:12]]
    D = D / D.sum(0)                                                   # share of attribution per platform
    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=200)
    im = ax.imshow(D.to_numpy(), cmap="Blues", aspect="auto", vmin=0)
    ax.set_yticks(range(len(D))); ax.set_yticklabels([NICE[i] for i in D.index])
    ax.set_xticks(range(D.shape[1])); ax.set_xticklabels([c.replace("_", " ") for c in D.columns], rotation=30, ha="right")
    for i in range(D.shape[0]):
        for j in range(D.shape[1]):
            v = D.iat[i, j]
            ax.text(j, i, f"{100 * v:.0f}", ha="center", va="center", fontsize=6.5,
                    color="white" if v > 0.6 * D.to_numpy().max() else TXT)
    cb = fig.colorbar(im, ax=ax, fraction=0.04); cb.set_label("share of mean |SHAP|", color=TXT2, fontsize=8)
    cb.ax.tick_params(labelsize=7, colors=TXT2)
    ax.set_title(title, fontsize=9, color=TXT, loc="left")
    ax.tick_params(colors=TXT2, labelsize=8)
    fig.tight_layout(); fig.savefig(fn); plt.close(fig)


heat(P, "LightGBM correction to the physics prior: drivers per held-out platform (%)", f"{FIG}/xai_point_heatmap{tag}.png")
heat(R, "Risk model: what drives under-forecasting (stranding direction) (%)", f"{FIG}/xai_risk_heatmap{tag}.png")

# calibration trajectory (upper-tail offset) from the extensions results
part = f"{E.OUT}/ext_partial{tag}"
if all(os.path.exists(f"{part}/{p}.json") for p in E.PLATFORMS):
    fig, axs = plt.subplots(2, 3, figsize=(8, 4.4), dpi=200, sharex=False)
    for ax, p in zip(axs.ravel(), E.PLATFORMS):
        c = np.array(json.load(open(f"{part}/{p}.json"))["extra"]["tcqr_c_hi"])
        full = c >= 999                                                # ACI level > 1 -> full-range interval
        top = max(1.0, np.nanmax(np.where(full, np.nan, c)) * 1.15)
        x = np.arange(1, len(c) + 1)
        ax.plot(x, np.where(full, np.nan, c), color=BLUE, lw=1.6)
        if full.any():
            ax.scatter(x[full], np.full(full.sum(), top), marker="^", s=18, color=TXT2, zorder=3)
            ax.text(0.98, 0.97, f"{full.sum()} full-range trip(s)", transform=ax.transAxes, ha="right", va="top",
                    fontsize=7, color=TXT2)
        ax.set_ylim(min(-1, np.nanmin(np.where(full, np.nan, c)) - 0.3), top * 1.08)
        ax.axhline(0, color="#cccccc", lw=0.8)
        ax.set_title(p.replace("_", " "), fontsize=8.5, color=TXT, loc="left")
        style(ax)
    for ax in axs[1]:
        ax.set_xlabel("trip index on the new platform", fontsize=8, color=TXT2)
    for ax in axs[:, 0]:
        ax.set_ylabel("upper offset c_hi (pp)", fontsize=8, color=TXT2)
    fig.suptitle("How the tail-wise calibration adapts to each new platform (A3 + TCQR, seed 0)",
                 fontsize=9, color=TXT, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(f"{FIG}/calibration_trajectory{tag}.png"); plt.close(fig)
print((P / P.sum(0)).mean(1).sort_values(ascending=False).head(8).round(3))
print((R / R.sum(0)).mean(1).sort_values(ascending=False).head(8).round(3))

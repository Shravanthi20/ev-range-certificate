# SOC-Bench

**SOC-Bench** is a cross-platform, online, leakage-checked benchmark for forecasting an electric vehicle's end-of-trip state of charge (SOC) before the trip starts, with prediction intervals.

## What it tests
A forecaster trained on 5 vehicle platforms is deployed on a 6th, unseen platform. It then forecasts every trip on that platform in time order, before the trip starts:
- the SOC drop (ΔSOC, in percentage points);
- a prediction interval around it.

After each trip, the method receives what a real vehicle's battery management system (BMS) reports: the true ΔSOC and the pack energy. Nothing else.

The benchmark scores:
- **Accuracy:** MAE, RMSE.
- **Interval quality:** coverage, width, Winkler score.
- **Reliability:**
  - coverage on the worst platform;
  - coverage over the first 20 trips on a new platform;
  - worst coverage over temperature × distance cells.
- **Decision metrics (reserve-aware):** violation rate, severe violation rate, mean shortfall, over-reservation.

## Data
**The benchmark does not redistribute data.** Download the original datasets and rebuild the trip table:

| Dataset | Where | License (check before use) |
|---|---|---|
| eVED (Leaf + PHEVs, map-matched) | github.com/zhangsl2013/eVED → Bitbucket | not stated in the repository; cite Zhang et al. (VTC2025-Spring) |
| VED static data | github.com/gsoh/VED | Apache-2.0 (repository) |
| BMW i3 (TU Munich) | IEEE DataPort, doi:10.21227/6jr9-5235 | IEEE DataPort terms; no redistribution |

To rebuild the trip table, run:

```
python scripts/build_trips.py /path/to/datasets_root /path/to/output_dir
```

- Expect `eVED/eVED_*_week.csv`, `VED-master/Data/VED_Static_Data_PHEV&EV.xlsx` and `BMWi3/Measurement Data/` under the datasets root.
- The script writes `trips.parquet`: 2,478 trips on 6 platforms. PHEV trips are kept only if driven on the battery alone (engine on in under 2 % of samples).

## Protocol
- **Folds:** leave one platform out, over all 6 platforms.
- **Online test stream:** the target platform's trips are processed in time order.
- **Planner inputs:** pre-trip inputs come at three fixed-seed noise levels, mimicking a route planner:
  - L0: optimistic;
  - L1: main, with ETA error comparable to published travel-time models (about 11–14 % MAPE);
  - L2: stress, adding route deviation and a per-driver bias.
- **Leakage checks** (`check_no_leakage` and the evaluator):
  - Post-trip quantities can never be inputs. These are ΔSOC, the end SOC, pack energy, the actual duration, HVAC power and the engine-on share.
  - A label is revealed only when its trip has ended. Predictions are made at departures and updates at arrivals; trips of a fleet overlap, so an update need not belong to the last prediction (`trip.name` identifies the trip).
  - The target's battery capacity is estimated only from its *completed* trips, shrunk towards the median capacity of the source platforms.

## Use

```python
import socbench as sb
T = sb.load_trips("trips.parquet", "L1")
results = sb.evaluate(MyMethod, T)      # MyMethod has fit(source), predict(trip)->(lo, point, hi), update(trip, y, energy_kwh)
print(sb.score(results))
```

`socbench.TCQR` is the tail-wise online conformal calibration layer from the accompanying paper, and it can wrap any quantile forecaster. `examples/lgbm_tcqr.py` combines it with a plain LightGBM quantile model. At L1 that example reaches 0.914 coverage, 0.898 on the worst platform and 0.047 upper-tail misses; its MAE is 5.8 pp (no physics prior).

## Reference results (L1, macro over 6 unseen platforms, 90 % intervals)
These come from the paper's full pipeline (`experiment.py`, `extensions.py`) and include re-implementations of A1 (Tymoshchuk et al., *Vehicles* 2026), A3 (IEEE TTE 2025, doi:10.1109/TTE.2024.3416532) and recent-data recalibration (*Processes* 2026).

| Method | MAE | Coverage | Worst platform | First 20 trips | Winkler | Reserve violation |
|---|---|---|---|---|---|---|
| A1 stacking + split conformal | 9.13 | 0.724 | 0.425 | 0.775 | 59.0 | 0.173 |
| Recalibration on recent trips | 3.78 | 0.900 | 0.843 | 0.775 | 28.6 | 0.074 |
| A3 online QRNN (tuned) | 3.31 | 0.825 | 0.697 | 0.692 | 23.5 | 0.101 |
| A3 + TCQR | 3.31 | 0.907 | 0.896 | 0.936 | 22.3 | 0.045 |
| Federated A3 + TCQR | 3.20 | 0.911 | 0.896 | 0.936 | 22.8 | 0.043 |

## Citation
Please cite the accompanying paper (in preparation) and the three dataset papers.

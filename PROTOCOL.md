# Experimental protocol (fixed before running the test folds)

Written 15 Dec 2026, before any held-out-platform result was computed. Every setting below is fixed in `experiment.py`. Any change made after seeing results must be reported as a deviation.

## Data
`data/trips.parquet` holds 2,478 real trips on 6 platforms:

| Platform | Trips |
|---|---|
| Nissan Leaf (EV) | 485 |
| PHEV 1.4 L | 791 |
| PHEV 1.5 L | 184 |
| PHEV 1.8 L | 87 |
| PHEV 2.0 L | 861 |
| BMW i3 | 70 |

- PHEV trips are battery-only: the engine was on in under 2 % of samples.
- **Target:** ΔSOC = SOC at the start − SOC at the end, in percentage points.

## Inputs, all known before the trip
- Planned distance.
- Planned duration: an ETA proxy, equal to the measured duration × lognormal noise with σ = 0.10, seed 0.
- Elevation gain and loss along the route.
- Start SOC.
- Outside temperature at departure.
- Hour of day and day of year, both cyclic.
- Platform specification: PHEV flag, mass, nominal usable capacity.
- Route attributes from the map (VED only; missing for the i3): mean speed limit, share of the route at 88 km/h or more, intersections, bus stops and focus points per km.

**Nominal capacity** is the platform median of |battery energy| / ΔSOC over trips with ΔSOC ≥ 3 pp. It stands in for the spec-sheet value, because the exact PHEV models aren't given. Ablation E5 removes it.

## Main protocol: leave one platform out, online
- Train on 5 platforms and test on the 6th.
- Test trips are processed in time order. At trip *n*, a method may use the true ΔSOC of the target platform's trips 1 … n−1, because the BMS reports it after each trip.
- Nominal coverage: 90 % two-sided (α = 0.10). The upper miss rate, P(true ΔSOC > upper bound), is the stranding proxy. Its target is 5 %.

## Methods

**Baselines:**
- **B0 point baselines:** persistence (ΔSOC = 0); distance-rate (A1's baseline); the physics prior alone.
- **B1, re-implementation of Tymoshchuk et al., *Vehicles* 2026:**
  - inputs: start SOC, distance and temperature (A1's own inputs, minus the car's range estimate, which these datasets don't record)
  - stacking of RF, ET, GB, HGB, GPR, MLP, XGB, CatBoost, EBM and NGBoost, weighted by non-negative least squares
  - the physical clip 0 ≤ ΔSOC ≤ start SOC
  - normalised split conformal, with scale = max(spread of the learners, 0.25)
  - calibrated on source trips
  - **B1+** is the same method with our full set of inputs.
- **B3, re-implementation of the online adaptation in *IEEE TTE* 2025 (doi:10.1109/TTE.2024.3416532):**
  - a quantile regression neural network for the 5 %, 50 % and 95 % quantiles of trip energy (kWh)
  - inputs: our features
  - online: the last hidden layer is updated by SGD after every target trip
- **Standard conformal variants, on our point model:**
  - split conformal, source-calibrated (SCP)
  - CQR
  - weighted conformal with density ratios from a logistic classifier (WCP)
  - ACI on SCP
  - recalibration on recent target trips only (RECAL, as in *Processes* 2026)

**Proposed (PROP):**
- **Point model:** a physics prior for energy (kWh) + a LightGBM correction, turned into ΔSOC with the nominal capacity.
- **Online correction:** a platform-level ratio correction with shrinkage κ = 10, over a window of the last W = 200 target trips.
- **Scores:** normalised |error| / (1 + |predicted ΔSOC|).
- **Conformal quantile:** weighted over source scores (total prior mass m0 = 20 pseudo-trips) and the target's past scores (weight 1 each, last W = 200).
- **ACI step:** γ = 0.01 on the level.

## Settings
These are fixed in advance and not tuned on any held-out platform.

| Setting | Value |
|---|---|
| α | 0.10 |
| m0 | 20 |
| κ | 10 |
| W | 200 |
| γ | 0.01 |
| Normalisation offset | 1 pp |
| LightGBM | 300 trees, learning rate 0.05, 15 leaves, min_child_samples 20 |
| Source calibration | 25 % of (vehicle, ISO-week) groups |

## Metrics
- MAE and RMSE of ΔSOC
- Coverage (PICP) and mean width (MPIW)
- Winkler interval score at α = 0.10
- Upper miss rate
- Coverage by trip index: trips 1–20, 21–100, and over 100

**Comparison and statistics:**
- Each fold is reported, and the 6 platforms are averaged as a macro mean.
- Paired block bootstrap: 2,000 resamples of (vehicle, week) blocks within each fold, for the difference in Winkler score and in absolute coverage error between PROP and each baseline.

## Deviations, recorded after the first quick run (15 Dec 2026)
All of these are bug fixes or fairness fixes, and each applies to every method. No setting of the proposed method (α, m0, κ, W, γ, the offset, or the LightGBM parameters) was changed.

1. **Interval clipping.** Intervals are clipped to the physical range [−10, 100] pp before scoring. Before the fix, WCP and ACI could produce infinite intervals, which gave NaN Winkler scores and silently dropped those folds from the macro average.
2. **Source calibration for our point model.** It now uses 5-fold out-of-fold (CV+-style) conformity scores, and the final model is fitted on all source trips. Before, the point model was fitted on only 75 % of the source trips, while B3 used 100 %. CQR and B1 still use the 25 % held-out split.
3. **WCP classifier inputs.** The density-ratio classifier no longer uses the platform-constant features (PHEV flag, mass, capacity). With them the classes separate perfectly, so the weights collapse.
4. **ACI with a level above 1.** When the ACI level exceeds 1, the score quantile is now a large finite number (1e3) instead of infinity.
5. **Seeds.** B3 is averaged over 3 seeds. The LightGBM-based methods are deterministic for fixed data, so a 5-seed loop would be identical.
6. **A2 protocol dropped.** The A2 protocol (1-minute energy windows) is not reproduced, because it is a different task (segment-level, not trip-level). A2 is compared in the discussion only.
7. **B3 retuned (deviation 7).** In the first full run, B3 trained for a fixed 300 epochs and overfitted: MAE 4.88, worse than the 3.30 it scored in the 60-epoch quick run. B3 now gets:
   - early stopping on held-out source vehicle-week blocks (patience 20, at most 500 epochs);
   - offline learning rate and weight decay chosen from {1e-3, 3e-3} × {0, 1e-4} by validation pinball loss;
   - online SGD learning rate and steps chosen from {1e-4, 1e-3, 1e-2} × {1, 5} by an inner leave-one-source-platform-out simulation, scored by mean Winkler.

   All tuning uses source data only. B3 now gets a tuning budget that PROP did not get. The untuned B3 results are kept in `results/*_B3untuned.json`.
8. **Target capacity leakage fixed (deviation 8).** Earlier runs gave the held-out platform a nominal capacity equal to the median of |energy| / ΔSOC over all of its own trips, which uses test labels.
   - The capacity used at trip n is now (ΣE + 0.5·c0) / (ΣΔSOC/100 + 0.5), summed over the target's trips 1 … n−1 with ΔSOC ≥ 3 pp.
   - c0 is the median of the source platforms' capacities.
   - Pack energy and ΔSOC are both reported by the BMS after every trip, so this uses only past information.
   - The change applies to every method that uses capacity: the physics prior, PROP, B1+ and B3.
   - The old, leaky setting can still be run with `--oracle-cap`, as a sensitivity check standing in for a spec sheet. Those results are in `results/v1_leaky/`.
9. **PROP layer applied to B3 (deviation 9).** The PROP layer is now one function (`prop_layer`) that also runs on top of the tuned B3 forecaster:
   - B3's online median serves as the point forecast.
   - Source scores come from out-of-fold offline B3 medians.

   Each PROP variant now keeps its own ACI state. Before, the variants shared the state driven by PROP's misses, so PROP_noCorr changes slightly.
10. **Realistic pre-trip inputs (deviation 10, fixed before these runs).** Before this change, the planned distance and elevation were the values actually driven or measured, and the ETA was the real duration × LN(0, 0.10). That level is kept as L0 (optimistic).

    | Level | Role | Planned distance | ETA | Elevation gain and loss |
    |---|---|---|---|---|
    | L0 | optimistic | as driven | real duration × LN(0, 0.10) | measured |
    | L1 | main, route-planner | × LN(0, 0.05) | × LN(0, 0.20) | × LN(0, 0.15) |
    | L2 | stress | × LN(0, 0.15) | × LN(0, 0.35) × a per-vehicle bias LN(0, 0.10) | × LN(0, 0.30) |

    - **What each noise stands for.** Distance noise covers the planned route vs. the route driven. ETA noise covers routing-engine ETA error. Elevation noise covers the map's terrain model vs. the measured profile. The per-vehicle bias in L2 covers a driver who is consistently faster or slower than the planner.
    - **Where the noise goes.** It is applied to source and target trips alike, so models are trained on the same kind of inputs they would get in deployment.
    - **Fixed seeds.** Noise seeds are 0 and 10.
    - **Unchanged inputs.** Map attributes (speed limits, intersections) come from the planned route and are left as they are. Outside temperature at departure is measured, so it is also unchanged.
    - **Headline results.** L1 is the headline result set.

## Extensions (fixed 16 Dec 2026, before any of these runs)
Run on input levels L1 (main) and L2 (stress), all 6 held-out platforms, in `extensions.py`. Settings shared with PROP: α = 0.10, m0 = 20, W = 200, γ = 0.01. No new tuning on target platforms.

**E1. Tail-wise online CQR mixture on the A3 forecaster (`B3+TCQR`)** — the proposed refinement.
- **Scores.** For each tail, the signed exceedance of A3's own online quantiles:
  - upper: e_hi = y − q̂95
  - lower: e_lo = q̂05 − y
- **Quantiles.** Each tail gets its own weighted conformal quantile, taken over source out-of-fold exceedances (total mass m0) plus the target's last W exceedances. Each tail also runs its own ACI, aiming at α/2.
- **Interval.** [q̂05 − c_lo, q̂95 + c_hi].
- **Why.** It keeps the forecaster's input-dependent width, which the width-normalised score in `prop_layer` throws away. It also controls the stranding tail directly.

**E1b. Ablation `B3+CQRmix`.** The same, but with the single symmetric CQR score max(e_lo, e_hi) at level 1 − α, with one ACI.

**E2. Federated A3 (`FL-B3`, `FL-B3+TCQR`).**
- **Setup.**
  - FedAvg, where the 5 source platforms are the clients.
  - Each round: 2 local epochs of Adam per client (with the centrally tuned offline learning rate and weight decay), then an average weighted by client size.
  - Early stopping on the clients' pooled held-out validation blocks (patience 10 rounds, at most 150 rounds).
- **New platform.** The held-out platform joins as a new client. It gets the global model, then the centrally tuned online SGD, then E1's calibration. Its source exceedances come from the client-local validation blocks under the global model.
- **Comparison.** Centralised A3 vs. FL-A3, each with and without E1.

**E3. Conditional coverage (new metric for every method).**
- Within each platform, split trips into terciles of outside temperature × terciles of planned distance (9 cells).
- Report the worst-cell coverage and the mean |cell coverage − 0.9| over cells with at least 10 trips, macro-averaged over platforms.

**XAI (analysis only, no effect on any metric).**
- TreeSHAP on the LightGBM residual point model, using the source fit of each fold.
- TreeSHAP on a LightGBM model that predicts A3's upper-tail exceedance, to show what drives risk.
- The trajectory of the calibration quantiles over the trips.
- **XAI deviation 11.** The risk model explains the source out-of-fold signed residual of the LightGBM point model, not A3's upper exceedance. That avoids retraining A3 a fifth time per fold. It is analysis only and changes no metric.

## Extensions II (fixed 16 Dec 2026, before these runs)

**E4. Group-conditional tail-wise calibration (`B3+TCQR-G`, `FL-B3+TCQR-G`).**
- **Groups.** Three bands of outside temperature at departure, set by HVAC physics rather than by results:
  - ≤ 5 °C: heating dominated
  - 5–20 °C: mild
  - above 20 °C: air conditioning
- I looked only at how many trips fall in each band before fixing them.
- **Per group,** each tail gets its own weighted conformal quantile, over:
  - that group's source out-of-fold exceedances (total mass m0 per group);
  - that group's last W target exceedances.
- **ACI.** Each tail in each group runs its own ACI with γ, aiming at α/2.
- **Unchanged.** Same α, m0, W and γ as before. The forecaster is the same as for B3+TCQR.

**E5. Reserve-aware decision metrics, for every method.**
- **Decision rule.** The driver departs with SOC s* = R + upper bound of ΔSOC, so that the forecast says they arrive exactly at reserve R. Arrival SOC is then R + (upper − actual ΔSOC).
- **Metrics:**
  1. Reserve violation rate: arrival below R. This equals the upper miss rate. Cite the reserve-violation metric in *Sustainability* 2026.
  2. Severe violation rate: arrival below R − 5 pp.
  3. Mean shortfall depth: E[(actual − upper)+], in pp.
  4. For methods with stored bounds: mean over-reservation E[(upper − actual)+], the cost of the safety margin.
- **For older methods,** the shortfall is recovered exactly from the stored per-trip Winkler score and width. The intervals are clipped to [−10, 100], so the recovery stays exact.
- **Second view, using recorded start SOCs.** With R = 10 %, a trip is declared safe if start SOC − upper ≥ R. Count the declared-safe trips that actually ended below R.

**T1. Theory.** The per-tail long-run coverage bound and the finite-sample mixture bound are written up in `THEORY.md`. Both are checked against the realised per-tail miss rates.

**Implementation convention.** The theorem needs a tail to count as a miss whenever its ACI level drops to 0 or below. If 1 − a_tail ≤ 0, the offset is set to −∞ (an empty half-interval). Within our stream lengths this never happens; the code asserts it.

## Extensions III (fixed 16 Dec 2026, before these runs)
All of the following are computed post hoc from the saved raw quantiles of the A3 forecaster and its federated version, so the forecaster is identical across variants. Shared settings as before: α = 0.10, m0 = 20, W = 200, γ = 0.01. The extensions are rerun at L0, L1 and L2 to produce these saved outputs. For existing methods, the results must reproduce earlier ones.

**E6. Physics-scaled tail-wise calibration (`TCQR-P`).**
- **Score.** Each exceedance is divided by a physics difficulty scale:

  σ(x) = 1 + 100 · (E_aux + E_grade) / capacity estimate.

- **Terms** (kWh, using the prior's fixed constants):
  - E_aux = (0.3 + 0.08·|T_out − 20|) kW × planned duration: the HVAC and auxiliary load;
  - E_grade = (m + 80) · g · elevation gain / 0.85: the climbing energy.
- **Why these two.** They are the energy terms whose real values deviate most from a planner-based estimate (cabin set-point, actual climbing).
- **Calibration.** The offsets are c·σ(x). Otherwise identical to TCQR, and the theorem still applies.

**E7. Per-vehicle hierarchical calibration (`TCQR-V`).** For each target trip, the calibration scores are:
- source scores, total mass m0;
- the same vehicle's last W scores, weight 1 each;
- other vehicles of the same platform, their last W scores, weight λ = 0.25 each.

Each vehicle runs its own ACI per tail. Theorem 1 then holds per vehicle.

**E8. Driver-change stress test (synthetic, labelled as such).**
- **The change.** On each target platform, take the vehicle with the most trips. From its median trip onward (in time order), multiply ΔSOC and pack energy by 1.20, simulating a more energy-hungry driver or HVAC use.
- **What runs on the stressed stream.**
  - The A3 forecaster, with its online SGD.
  - Then TCQR (platform-level) and TCQR-V (vehicle-level).
- **What is reported,** for that vehicle's 50 trips after the change:
  - coverage;
  - upper miss rate;
  - number of trips until the upper miss rate over 10 consecutive trips returns to 0.10 or below.

**E9. Decision Pareto curve.**
- **Sweep.** α ∈ {0.02, 0.04, 0.06, 0.10, 0.14, 0.20, 0.30}.
- **Hypothetical start SOCs.** s ∈ {15, 20, 25, 30, 35, 40} %, reserve R = 10 %.
- **Rule.** "Charge before departure" if s − upper bound < R.
- **Metrics,** over all (trip, s) pairs:
  - violation: no charge, but s − actual ΔSOC < R;
  - unnecessary charge: charge, but s − actual ΔSOC ≥ R.
- **Methods on the same A3 forecaster:**
  - raw A3 band (one point only);
  - source-only CQR (m0 only, no target scores, no ACI);
  - target-only recalibration (no source mass);
  - CQRmix, TCQR and TCQR-G.

**E10. Worst-cell reference under perfect calibration.**
- For each method and platform, use the actual sizes of the temperature × distance cells (cells with at least 10 trips).
- Simulate per-cell coverage as Binomial(n_c, 0.9)/n_c, 10,000 times.
- Report the macro-average expected worst cell and the mean |gap|, with 2.5–97.5 % bands. Observed values inside the band mean they cannot be told apart from perfect conditional calibration.

**E11. Input-noise robustness curve.** Coverage, reserve violation and Winkler score across L0, L1 and L2, for A3, A3 + TCQR and FL-A3 + TCQR. The noise sizes are to be justified from published routing-ETA error studies; this is a documentation step and does not change L1 or L2.

## Extensions IV (recorded 16 Dec 2026, before any of these were run)

**E12. Online risk control of the reserve shortfall (TCQR-R).**
- Upper bound: hi_t = û_t + q_t + θ_t, where q_t is TCQR's source-target mixture quantile at the fixed level 1 − α/2 (no ACI), and θ_t is a risk-control offset.
- Loss: ℓ_t = min((y_t − hi_t)_+, B) with B = 20 pp, i.e. the shortfall below the reserve under the departure rule SOC = R + hi.
- Update: θ_{t+1} = θ_t + η(ℓ_t − β), with η = 1.0 and θ_1 = 0 (Feldman et al. 2023, rolling risk control).
- Targets: β ∈ {0.05, 0.10, 0.20} pp of mean shortfall. The lower tail stays TCQR.
- Report: realised mean shortfall vs β, severe violation (> 5 pp), violation rate, over-reservation, coverage, Winkler. The comparison with TCQR is made at matched mean over-reservation (TCQR's α swept over the E9 grid, interpolated).

**E13. Per-driver risk levels.**
- Each vehicle is assigned a profile by its rank in the sorted vehicle-id list, cycling: cautious (α = 0.04), standard (0.10), relaxed (0.20).
- Scores are pooled at platform level as in TCQR; the ACI levels are kept per vehicle, at that vehicle's α.
- Report per profile: realised upper-miss rate vs α/2, the per-vehicle Theorem 1 check, and the E9 charge-before-departure rates (start SOC 15–40 %, R = 10 %).

**E14. Other forecaster families.**
- F2: LightGBM quantile regression (5/50/95 % of trip energy, the `LGB` settings of `experiment.py`), static after source training.
- F3: NGBoost with a Normal distribution on trip energy (500 estimators, learning rate 0.03), static.
- Both use the same features, online capacity and conversion to ΔSOC as A3; source scores are 5-fold out-of-fold, grouped by vehicle-week.
- Calibrators: raw band, source-only CQR, target-only recalibration, TCQR. Inputs L1 and L2, one deterministic run.

## Extensions V: revision analyses (recorded 17 Dec 2026, before any of these were run)

Prompted by an external pre-submission review. All use inputs L1 unless stated, the saved raw A3 quantiles (3 seeds) and the existing settings α = 0.10, m0 = 20, W = 200, γ = 0.01, unless the item varies them.

**E15. Calibrators on the same A3 band (fair comparison).** Raw A3 band; source-only CQR; target-only recalibration (RECAL); ACI on target scores only (symmetric, no source mass); CQRmix (symmetric mixture + ACI); conformal PID (E16); TCQR. Report MAE, coverage, worst platform, first 20 trips, first 20 trips excluding full-range intervals, Winkler, upper miss, number of full-range intervals.

**E16. Conformal PID control** (Angelopoulos, Candès & Tibshirani, NeurIPS 2023), applied per tail to the signed scores e− and e+, target α/2 each, quantile tracker plus log-tan integrator, no scorecaster (trips are not a regular time series). Constants from the authors' public code: Csat = 5, KI = 10, learning rate proportional to the score range over the last 50 trips. Learning rates {1, 0.5, 0.1, 0.05} are all reported; none is tuned on the test platforms. Two starts: q1 = 0 (as in the reference code) and q1 = the source out-of-fold quantile at 1 − α/2 (same information as TCQR).

**E17. Ablation.** TCQR without source scores (m0 = 0), without the online level update (fixed level), and without separate tails (= CQRmix).

**E18. Sensitivity.** m0 ∈ {5, 10, 20, 50, 100}, W ∈ {50, 100, 200, 500}, γ ∈ {0.005, 0.01, 0.02, 0.05}, one at a time. Report coverage, worst platform, first 20, Winkler, upper miss.

**E19. Full-range intervals and infeasible departures.** A full-range interval is an upper bound at the 100 % ceiling caused by an infinite offset. Count them per method (all trips and first 20). Count trips where R + upper bound > 100 % (R = 10 %), for which the departure rule cannot be followed.

**E20. Statistics over three seeds.** Repeat the paired block bootstrap (vehicle-week blocks, within platform, 2000 resamples) on per-trip outcomes averaged over the three seeds. Report 95 % block-bootstrap intervals for each platform's coverage. Report reserve-decision metrics (Table 5) as three-seed means.

**E21. Bound sizes.** Tabulate the Theorem 1 bound (1 − α/2 + γ)/(γ T) and the Theorem 2 excess (110 − θ1 + ηB)/(η T) per platform.

**E22. PHEV battery-only filter.** Rebuild the benchmark with engine-on share limits of 5 % and 10 % (main: 2 %). Report trips per platform. Re-run the A3 pipeline (tuning, 3 seeds, out-of-fold source scores) and E15's TCQR, raw A3, RECAL and ACI on each, inputs L1.

**E23. Stacking baseline sanity check.** In-domain MAE of the A1 stacking re-implementation on each platform (5-fold, grouped by vehicle-week), next to the same-split LightGBM point model, to show the re-implementation works when there is no platform shift.

#### Extensions V: execution notes (17 Dec 2026)
- E19 full-range counts were also computed for TCQR-G/-P/-V and FL-A3 + TCQR (`results/revision_L1_extra.csv`) and for the two static forecaster families (`forecasters.py` now writes `results/forecasters_L1_rev.{csv,md}`; the original E14 files are untouched).
- E22 is evaluated for A3 raw band, RECAL, ACI and TCQR with the E15 implementations (`results/e22_eng05_L1.md`, `results/e22_eng10_L1.md`).
- Conformal PID: the learning rate reported in the paper (0.1, zero start) was chosen as the one closest to target on the test results, which favours conformal PID. All eight settings are listed in `results/revision_L1.md`.
- No setting of TCQR was changed after seeing these results; the E18 sensitivity results are reported, not used for selection.

## Exploratory checks (23 Dec 2026), after seeing all test results; not confirmatory
- `headroom_check.py`: hindsight-best source platform and m0 per target, to bound what learned source weights could gain. Not a method result.
- `certificate_check.py`: feasibility of an anytime-valid certificate on the reserve-violation rate. If it enters the paper, thresholds and bets must be justified without the test results and the post-hoc origin stated.

## Extensions VI: anytime-valid trust certificate (fixed 23 Dec 2026, before any run listed here)
**Origin, to be stated in the paper.** The idea was added after all earlier test results were known, and a feasibility check at L1 (`certificate_check.py`, tau = 0.10/0.15/0.20, A3 and TCQR) was seen first. E25-E29 on the six platforms are therefore exploratory. Only E30 can be confirmatory.

**Rule.** x_t = 1 if trip t uses more SOC than the upper bound shown (arrival below the reserve). p_t is its probability given the past; the claim is about the running average of p_t over the trips so far, not about each trip or the future.
- Evidence K_T(tau) = mean over b of (1-b)^S / (1-b tau)^T, S = misses among the T counted trips, b on the fixed uniform grid 0.05, 0.10, ..., 0.95. The grid does not depend on tau, so U_T = smallest tau with K_T(tau) >= 1/delta is a time-uniform upper confidence bound. (The feasibility check scaled bets by tau; changed for this theoretical reason.)
- Certified at T when U_T <= tau. Main setting tau = 0.10 (twice the nominal 0.05 tail), delta = 0.05. tau = 0.15 and 0.20 are reported as secondary.
- Only informative trips are counted: a trip whose upper bound is 100 pp is skipped (known before the trip). Time to certificate is given in completed trips, skipped ones included.
- The status is live: it is withdrawn if U_T rises above tau. Alarm: K-_T(tau) = mean over c in {0.25, 0.5, 1, 2, 4, 8} of (1+c)^S / (1+c tau)^T >= 1/delta.

**Runs.**
- E24 simulation: false-certificate and false-alarm rates with average risk at tau (constant, drifting, bursty), against re-checking a Clopper-Pearson bound after every trip; and trips needed against true risk.
- E25 platforms: A3 raw, CQRmix, conformal PID (lr 0.1), RECAL, ACI, TCQR without online update, TCQR, at L0, L1, L2, 3 seeds. Reported: trips to first certificate, share of later trips still certified, miss rate after the first certificate, final U_T, width at certification.
- E26 LightGBM-QR and NGBoost with TCQR and raw, L1. E27 FL-A3 raw and with TCQR, L1.
- E28 per vehicle (vehicles with at least 44 trips), L1, scores pooled as before, one certificate per vehicle.
- E29 driver-change stream (vehicle +20 % use): is the certificate withdrawn or an alarm raised?
- E30 external confirmation, sealed: Tesla Model 3 and Model Y trips (KU Leuven, doi:10.48804/8KPDTW), not downloaded or inspected at the time of writing beyond the article's text. Train on all six platforms, settings unchanged, one run per vehicle at L1. Primary outcomes: TCQR coverage, first-20 coverage, upper-miss rate, certificate at tau = 0.10. Trip filters as for eVED (>= 0.5 km, valid SOC). All results are reported, whatever they show.

### E30 replacement dataset (23 Dec 2026, before any forecast on it)
The KU Leuven data could not be obtained, so E30 uses the TUM UDS field data instead (Schreiber et al., eTransportation 27, 2026, 100518, doi:10.1016/j.etran.2025.100518; CC BY-NC 4.0): VW ID.3 (2 cars) and CUPRA Born (5 cars), Germany, logged with SOC, speed and ambient temperature. The files were already on disk; no forecaster or calibrator had been run on them.
- **Seen before fixing these rules** (`tum_trips.py`): trip counts, distances, SOC drops, SOC use per km, temperatures and dates per car. No forecast, error or coverage.
- **Trips.** Split where speed stays at or below 1 km/h, or is missing, for more than 5 min. Kept if >= 0.5 km, less than 10 % of the time lost in logging gaps of 5 s or more, and an SOC reading within 2 min of both ends.
- **Platforms.** ID.3 and CUPRA Born are two car types but share the same battery and motor; the paper must say so and not count them as independent powertrains.
- **Inputs.** The data have no elevation, speed limits or map objects. Inputs that are missing here are also removed from training on the six source platforms; they are not filled in.
- **Order.** Any new method is designed on the six old platforms only, and its settings are written here first. Then one run at L1, 3 seeds, all results reported. Neither new platform is used to train the forecast for the other.
- Primary outcomes as listed under E30.

## Extensions VII: evidence-gated ("earned") reserve margin (23 Dec 2026, developed on the six old platforms only)
**Method.** The lower tail is TCQR's. For the upper tail, before trip t+1 the spare misses are h_t = max{ j >= 0 : K_{t+1}(S_t + j; tau) >= 1/delta } (-1 if none), with S, t counted over informative trips. The upper-tail level is a = a_min + (a_max - a_min) * min(max(h_t, 0) / 4, 1), and the added margin is the (1-a) quantile of the source(mass 20)-target(200) mixture *without* the extra mass at +infinity, so the range is never uninformative because of the calibration; its safety rests on the certificate, which holds for any rule that uses only the past. There is no ACI update.
**Choice of settings (exploratory, L1, 27 combinations, results/earned_dev_L1.csv).** Rule: largest share of trips under a valid certificate among settings whose mean over-reservation is within 1 % of TCQR's. Chosen and now fixed: a_min 0.02, a_max 0.08, need 4 (tau 0.10, delta 0.05). A tie (a_max 0.10) was broken towards the smaller level. With the stricter rule "not above TCQR" and each platform left out of the choice in turn, the certified share is 0.486 against TCQR's 0.407 (over-reservation 8.22 against 8.20 pp). A guard against recent misses (CUSUM, per stream or per car) was tried and dropped: no gain.
**E31.** Fixed setting at L0-L2 and with FL-A3, against TCQR, constant levels 0.02 and 0.05, and anytimeCP-Run (Fang, arXiv 2611.20905, Algorithm 1; target 0.10, delta 0.05, gamma 0.01, smallest allowed buffer, three margins) on the same mixture.

### E30 final settings (fixed before the run; final_test.py)
- Targets: VW_ID3 and CUPRA_Born, trips pooled over cars in time order. Source: the six old platforms; one tuning run on source data, 3 seeds, L1 noise (distance LN 0.05, ETA LN 0.20) with a new random stream for the new trips.
- Removed from all platforms: elevation gain/loss (also set to 0 in the physics term), speed limits, intersections, bus stops, points of interest.
- The logs have no pack current, so capacity cannot be estimated online; the published net capacity of 58 kWh is used. Mass 1800 kg (rounded kerb mass). Missing temperature: last value seen on the same car, else the source median.
- Sensor glitches removed: speed above 200 km/h, SOC of 0.
- Methods: A3 raw, RECAL, ACI, CQRmix, conformal PID (0.1, zero start), TCQR, constant 0.02, earned margin, anytimeCP-Run (mixture margin, its best on the old data).
- Primary: coverage, first-20 coverage, upper-miss rate, trips to certificate, share of trips certified; earned margin against TCQR. Secondary: over-reservation, width, trips over 20 km, per car (cars with at least 44 trips).
- One run. Everything is reported.
- Dry run of the code on the BMW i3 with the reduced inputs (results/smoke_test) before E30; nothing was changed afterwards.

### Results of E30-E32 (23 Dec 2026)
- E30 was run once (results/final_test, final_test.md). Earned margin: first certificate at trip 45 in 6 of 6 runs; certified trips 0.917 (ID.3) and 0.900 (CUPRA) against 0.725 and 0.629 for TCQR; over-reservation 3.52 and 1.76 pp against 3.84 and 1.87; miss rate 0.066 and 0.063 against 0.051 and 0.050; coverage 0.882 and 0.886 against 0.897 and 0.899. Weak: trips over 20 km (coverage 0.77) and single cars (certified in 10 of 18 runs, TCQR 13 of 18).
- E31: results/earned_eval.csv. E26: results/cert_families.csv.
- E32 (added after E30 was started, not fixed in advance): closed-loop simulation, 1000 streams for each of 5 scenarios, false certificates <= 0.5 % (results/earned_sim.csv).
- The paired bootstrap in the paper (over-reservation and miss rate, vehicle-week blocks) follows the method of the earlier comparisons (results/earned_bootstrap.txt).

## Extensions VIII: trip-size-aware margin (23 Dec 2026)
E30 showed under-coverage on trips over 20 km. The ID.3/CUPRA data are development data from here on. Diagnosis (long_diag.py): the offset is the same in pp for all trips while the error grows with trip size. Candidates (longfix.py): scores divided by s = c + forecast median, c in {2, 5, 10, 20}; or by s = c + raw band width; certificate gate pooled, or separate for trips planned at up to 20 km and above 20 km. Zoe data: only trip counts will be looked at before the settings are fixed.

Round 1 result (results/longfix_dev.csv): scaling by 2 + median with the separate gate raises long-trip coverage on ID.3/CUPRA from 0.767 to 0.924, but raises over-reservation on the six old platforms from 8.26 to 11.47 pp.
Round 2 (written before running): scores unscaled for small forecasts and scaled only above a knee, s = max(c, median)/c, c in {5, 10, 20, 30}; also s = sqrt(c + median), c in {2, 5}. Selection rule over rounds 1 and 2: among variants whose mean coverage on trips over 20 km is at least 0.85 on ID.3/CUPRA and whose mean certified share over the eight platforms is no lower than the current method's minus 0.02, take the smallest mean over the eight platforms of (over-reservation / current method's over-reservation). The choice is repeated leaving out each platform in turn. No third round.

Round 2 result (results/longfix_dev2.csv, longpick.py): the rule selects s = sqrt(2 + max(median, 0)) with the separate gate, also when any one platform is left out. On ID.3/CUPRA, trips over 20 km: coverage 0.767 -> 0.858, upper miss 0.133 -> 0.068, over-reservation 6.20 -> 7.73 pp; certified share 0.908 -> 0.906. On the six old platforms over-reservation 8.26 -> 9.23 pp, certified share 0.528 -> 0.538. Coverage on long trips stays below the nominal 0.90.

### Fixed for the next final test (E33), written before any forecast on the new data
- Method: scores divided by s = sqrt(2 + max(median, 0)) for both tails; a trip needs spare misses overall and within its own group (planned distance up to 20 km / above 20 km); everything else as in Extensions VII. Comparators: the earned margin of Extensions VII and TCQR.
- Data: Renault Zoe, Zenodo 7033914 (one car, Jan 2020 to May 2021). Rule: km >= 0.5, SOC present within 120 s of start and end (inclusive), lost time < 0.1: 374 trips, 46 over 20 km. The first count used a strict 120 s bound and dropped 1 Hz readings at exactly 120 s; corrected before any forecast. Nominal capacity 22 kWh (median of available energy / SOC is 22.3). No outside temperature: the training median is used. The per-minute 2019 file holds almost no data. The EVE Pilot Zoe is added as a second car if its licence allows and it can be downloaded; its server returned 503 on 23 Dec 2026.
- Planned distance and duration noise as in E30, seed 33. Three training seeds. Run once.
- Primary: coverage on trips over 20 km, new against Extensions VII. Secondary: certified share, over-reservation, overall coverage. All are reported whatever they show. With 46 long trips from one car the test is weak on its own.
- EV Watts (vehicles and vehicletrips tables) was checked and left out: no SOC, energy or model per trip.

E33 details added before the run (23 Dec 2026): the EVE Pilot car is dropped at the study owner's decision (repository closed until 4 January 2027), so E33 is the Zenodo Zoe alone. Training data, reduced inputs, tuned configuration and out-of-fold source scores are those of E30 (six development platforms; ID.3/CUPRA are not added to training). Nominal Zoe mass 1470 kg. Rehearsal: the same script must reproduce the saved ID.3 forecasts before the Zoe is run.

### Result of E33 (run once, 23 Dec 2026; results/zoe_test, results/zoe_test.log)
Rehearsal reproduced the saved ID.3 forecasts exactly. Primary outcome, coverage on trips over 20 km: 0.957 (Extensions VII) and 0.964 (length-aware), difference +0.007, CI -0.019 to +0.042: no benefit shown; over-reservation on those trips +3.2 pp. Secondary: certified share 0.624 and 0.665 against 0.535 for TCQR; certified at 121-137 in all runs; over-reservation 6.63 and 6.83 against 5.87 pp; coverage 0.891 and 0.906 against 0.889. The paper keeps the Extensions VII margin as the main method and reports the extension as unconfirmed. Other comparators on the Zoe (zoe_extra.py) were computed after the run from the saved forecasts. Correction: anytimeCP-Run gives its first usable bound at trip 178 on all three final-test types (an earlier draft said 200 or more).

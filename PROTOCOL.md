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
- Test trips are processed in time order. At trip *n*, a method may use the true ΔSOC of the target platform's trips 1 … n−1, because the BMS reports it after each trip. *[Note of 29 Dec 2026: too wide when trips overlap; replaced by the online information-availability rule in Extensions XXIV.]*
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
  - online: the last hidden layer is updated by SGD after every target trip *[Note of 29 Dec 2026: since Extensions XXIV, when the outcome of the trip has become available at its arrival.]*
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
   - The capacity used at trip n is now (ΣE + 0.5·c0) / (ΣΔSOC/100 + 0.5), summed over the target's trips 1 … n−1 with ΔSOC ≥ 3 pp. *[Note of 29 Dec 2026: since Extensions XXIV, over the trips that have ended at the departure of trip n.]*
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

### Baseline comparison (23 Dec 2026, descriptive, after both final tests)
`baseline_compare.py` compares the earned margin with the unmodified A3 forecasts (online QRNN of Zhu et al. 2025, our re-implementation) on the saved forecasts, with a block bootstrap over vehicle-weeks. No setting was changed. On the Zoe the differences in coverage and miss rate are not significant. Output: results/baseline_compare.csv.

## Extensions IX: analyses asked for by two pre-submission reviews (23 Dec 2026, written before running)
All data here have been used before, so everything below is descriptive or post-hoc. No setting of the method is changed, whatever the results show. Scripts: `revise_train.py`, `revise_eval.py`.
- **R1 Margin curve.** Constant levels 0.01 to 0.15 against the earned margin: share of trips certified and miss rate against unused reserve. For each type the constant curve is also read (linear interpolation) at the earned margin's unused reserve. If the earned margin is not above the constant curve, the paper says so.
- **R2 Best calibrators.** RECAL, ACI, CQRmix, conformal PID, TCQR, constant 0.02 and the earned margin on the same streams, with paired differences.
- **R3 Trip distance.** Up to 5, 5-10, 10-20, 20-50 and over 50 km; plus trips with a large draw (10 pp or more) and trips whose forecast arrival SOC is 30 % or less.
- **R4 Cars.** Each of the 8 test cars alone; each car left out in turn; the car as the unit (exact sign-flip test on per-car differences, bootstrap over cars).
- **R5 Sensitivity on the test types.** One at a time: a_min 0.01/0.03, a_max 0.05/0.10, spare misses 2/8, source mass 10/50, window 100/400, tau 0.05/0.15, delta 0.01/0.10.
- **R6 BEVs only.** Forecaster tuned and trained, and source scores computed, on the BMW i3 and Leaf only (555 trips); same three test types, 3 seeds. Also: full forecaster with BEV source scores only.
- **R7 Sudden change.** SOC use of every trip multiplied by 1.2 or 1.4 from the middle of each test stream on; the forecaster updates on the changed stream. Reported: miss rate before, in the first 50 trips after and later; certificate withdrawn or alarm raised. Also saved results by temperature (below 5, 5-15, above 15 C) for the ID.3 and Born.
- **R8 Overlap.** Number of trips that start before an earlier trip of the pool has ended, and a rerun in which the forecaster, scores and certificate use only trips already ended at departure.
- **R9 Cost.** Time per trip and memory of the forecast, update, margin and certificate on one CPU thread.
- **R10 Seeds.** Ten training seeds instead of three on the test types (seeds 0-2 must reproduce the saved forecasts).
- **Definition.** Unused reserve = mean over all trips of max(upper bound - SOC used, 0), bound clipped to 100. Used in every table.
- **Rerun note (23 Dec 2026).** The first run of `revise_train.py` used one CPU thread and did not reproduce the saved seeds 0-2 (largest difference 77 pp on one trip, median about 0.14 pp). Two threads reproduce them exactly (difference 0.0), one and four do not: the order of floating-point sums changes the trained network. The first run is kept in results/revise_1thread and not used. All retrained results use two threads.
- **R11 One owner, one car (exploratory, added after R4 was seen, before R11 was run).** R4 showed that the certificate of the pooled stream does not carry over to each car. R11 keeps the pooled scores but gives every car its own certificate and its own earned level. Reported next to the constant 0.02 for cars with at least 45 trips. The main method is not changed.
- **R12 (written before running).** Paired vehicle-week bootstrap of the earned margin against CQRmix, conformal PID, TCQR and the constant 0.02 on the test types; size of the misses (share above 5, 10 and 20 pp); fewest trips to a certificate for tau 0.05-0.20 and delta 0.01-0.10.

### Results of Extensions IX (23 Dec 2026; results/revise, logs results/revise_*.log)
- R1: at equal unused reserve the constant margin certifies 0.35 / 0.45 / 0.61 of the trips (ID.3 / Born / Zoe) against 0.92 / 0.90 / 0.62; development 0.42 against 0.53 (gain on four of six types). At equal reserve the earned margin misses slightly more trips.
- R2: more certified trips than CQRmix and conformal PID on all three types; less reserve on the ID.3 and Born, more on the Zoe; slightly higher miss rate than CQRmix.
- R3: over 20 km the coverage is 0.772 and 0.767 and the miss rate 0.134 and 0.132 (ID.3, Born), above the certified average of 0.10. All methods share this weakness.
- R4: seven of eight cars gain coverage over the baseline (exact p = 0.016). The pooled margin is certified in 13 of 21 single-car runs. R11 (own certificate per car, exploratory): 21 of 21.
- R5: a_min matters most; tau = 0.05 needs 266-564 trips.
- R6: BEV-only training gives the same conclusions. R7: slow reaction, 50-100 trips. R8: 16 and 55 overlapping trips, little effect. R9: about 7 ms per trip on one thread, about 34 kB. R10: all 30 runs certified.
- Theory: Theorem 2 is now stated with "less than or equal" (equality only if U = 1, where nothing is certified). Proposition 1 was extended to the next j trips and checked by enumeration (`tests/test_lookahead.py`).

## Extensions X: third final test, E34 (23 Dec 2026, written before the download)
- **Data.** "Electric Vehicle Usage and State of Health Data", TUM, doi:10.14459/2026mp1845276, CC BY-SA 4.0. Known so far only from the catalogue page: VW ID, CUPRA and Tesla Model 3 cars, 2021 to 2025, one-minute telemetry (SOC, temperature, mileage, range, RPM).
- **Order.** First only file structure, car list, dates, trip counts, distances, SOC drops, SOC resolution and temperatures are looked at. Then the trip rules are fixed here. Then one run. No forecast before that.
- **Test type.** Tesla Model 3 is the new vehicle type. The VW and CUPRA cars come from the same group as the data of E30 and may be the same cars; they are used only if shown to be different cars or periods, and then as further cars of known types, not as new types.
- **Method unchanged:** forecaster configuration, development training data, L1 noise, 3 seeds, two CPU threads, earned margin (0.02/0.08/4), tau 0.10, delta 0.05, m0 20, W 200.
- **Primary outcomes:** certified or not and the trip of the first certificate; share of certified trips of the earned margin against the constant margin at the same unused reserve. **Secondary:** coverage, miss rate and unused reserve against OQRNN, CQRmix, conformal PID, TCQR and constant 0.02; trips over 20 km; each car alone, with the pooled certificate and with its own certificate (first independent test of R11).
- Everything is reported whatever it shows.

### E34: rules fixed after counting, before any forecast (23 Dec 2026)
- **Cars.** The VW and CUPRA cars of this data set are the cars of E30 (same identifiers, matching dates) and are not used. The Tesla Model 3 is one car (drive log, May 2022 to Feb 2025). R11 (own certificate) therefore cannot be tested here; with one car it equals the pooled certificate.
- **Trips** (tesla_trips.py): drives less than 5 min apart without a rise in SOC are joined, as in E30; at least 0.5 km; positive duration. 2711 drives, 1910 trips, 1556 usable, 690 over 20 km, 357 over 50 km. A first count that read metres as kilometres was wrong and was discarded.
- **SOC** is logged in whole percent, so the SOC use has a rounding error of up to 1 pp. No correction is made. The one negative and the 73 zero values stay in.
- **Inputs.** Capacity 55.1 kWh (beginning-of-life value reported by the BMS), mass 1750 kg (rounded kerb mass), temperature = trip mean in the log, local time. Noise as in E30, seed 34. Training data, configuration and out-of-fold scores are those of E30; ID.3, CUPRA and Zoe are not added. Three seeds, two threads.
- **Primary outcomes.** (P1) Certified or not, and trip of the first certificate. (P2) Share of certified trips of the earned margin minus that of a constant margin with the same unused reserve (interpolated over the 15 levels of R1). (P3) Coverage on trips over 20 km, long-trip extension of E33 minus earned margin, 95% week-bootstrap interval.
- **Secondary.** All methods of the final tests; distance bins; first 20 trips; miss sizes.
- One run. Everything is reported.

### Result of E34 (run once, 23 Dec 2026; results/tesla_test, logs results/tesla_*.log)
Rehearsals reproduced the saved ID.3 forecasts (difference 0.0) and the published Zoe results. (P1) Certified in 3 of 3 runs, first at trips 47/45/45. (P2) Certified trips 0.838 against 0.718 for a constant margin with the same unused reserve (6.77 pp). (P3) Over 20 km (690 trips) the long-trip extension covers 0.882 against 0.820, difference +0.061, CI 0.047 to 0.076; miss rate 0.057 against 0.102; unused reserve on these trips +2.27 pp (CI 1.92 to 2.67). The extension is confirmed on this car. Secondary: coverage 0.878 (OQRNN 0.783), miss rate 0.071 (0.100); against CQRmix more certified trips (0.838 against 0.714) but 0.51 pp more reserve and a miss rate 0.012 higher; reserve against TCQR not significantly different (-0.36, CI -0.95 to 0.17). The Tesla is now used up as a test set.

## Extensions XI: third review; error found in the development data (23 Dec 2026, written before the runs below)
- **Error.** The proof of Theorem 1 used y >= -10 pp. The development data contain values down to -86.96. Cause: in 10 eVED trips (9 PHEV 2.0 L, 1 PHEV 1.4 L) the log starts with SOC = 0, a missing reading. In two BMW i3 logs (TripB04, TripB09) the car is parked and charging at the end of the log. None of this is regenerative braking. The data of E30 and E33 were filtered for SOC = 0; the development data were not.
- **S1 correction rule** (that of E30): SOC = 0 is a missing reading; the first valid reading must lie within 120 s of the start; logs that contain charging are left out. Effect: 9 trips repaired, 1 left out (first reading after 168 s), 2 left out (charging); 2475 trips.
- **S2 rerun.** Forecaster retrained on the corrected data with the tuned configurations and planner noise unchanged, for the six development types and the four test types; out-of-fold scores recomputed. The same script must first reproduce the saved forecasts from the uncorrected data. The registered final-test results stay as they are; the corrected results are reported next to them. If a conclusion changes, the paper says so.
- **S3 range.** All methods with the lower limit -100 in place of -10. SOC between 0 and 100 % gives y in [-100, 100] for every trip, so Theorem 1 then needs no further assumption.
- **S4 cost.** Training, forecast, calibration and update time, peak memory, size, stored scores, for OQRNN, TCQR and earned margin, one and two CPU threads.
- **S5 trade-off** (descriptive). Unused reserve at matched miss rate and certified trips and miss rate at matched reserve, constant levels 0.01 to 0.10, against TCQR, CQRmix, PID, earned margin, long-trip extension; which methods lie on the Pareto front.
- **S6 distance** (descriptive). Confidence intervals per distance bin; a separate certificate that counts only trips over 20 km (planned distance).

### Extensions XI: results
- Check: the uncorrected data reproduce all saved forecasts and scores exactly (difference 0.0; ten types, seeds 0-2). Correction as planned: 9 repaired, 3 left out, 2475 trips.
- Precision on the filter statement above: the TUM logs (ID.3, Born) were filtered for SOC <= 0. The Zoe has no trip with a zero. The Tesla data were not filtered; 16 of 1556 trips end at 0 %. Their use per km is similar to that of neighbouring trips, so they were kept. Without them: earned miss 0.071 (same), certified 0.857 instead of 0.838 (`review3_zero.py`).
- S2: earned margin certified in 12 of 12 runs with corrected data. Gains in coverage over OQRNN are smaller: ID.3 +0.086 (was +0.119), Born +0.130 (+0.205), Tesla +0.076 (+0.095). **Changed conclusion:** CQRmix now certifies more trips than the earned margin on the ID.3 (0.95 / 0.90) and the Born (0.91 / 0.90), fewer on the Zoe (0.62 / 0.67) and the Tesla (0.73 / 0.85). Reported in the paper.
- S3: miss rate, reserve and certified trips identical; coverage changes by at most 0.0004.
- S5: at the same miss rate the earned margin needs 2, 6, 9 and 17 % MORE reserve than a constant. It is on the Pareto front for certified trips on all four types and never on the front for miss rate.
- S6: certificate on trips over 20 km only: never reached by OQRNN, TCQR, CQRmix, PID or the earned margin; on the Tesla by the extension (after 545, 47, 438 long trips) and by the constant 0.02 (510, 413, 405).
- S4: about 2 ms per trip on one thread, peak 454 MB (software about 400 MB). This replaces the earlier 7 ms. No embedded board was available.

### Audit after Extensions XI (23 Dec 2026)
The method was rewritten from the paper text alone (`independent_check.py`, no project imports): 60 of 60 comparisons (ten types, raw and corrected data, TCQR, earned margin, extension; three seeds each) agree in coverage, miss rate, reserve, first certificate and certified trips. The text was incomplete in one place: the lower end of the extension uses the fixed level 0.05 without ACI. The median time to a certificate at a risk of 7 % is given as about 550 (30,000 records) instead of 529 (4,000 records).

## Extensions XII: corrected data in the main tables (24 Dec 2026, written before the runs)
- Decision of the authors after Extensions XI: all main tables and figures use the corrected development data (rule S1). The registered results with the uncorrected data move to the separate section.
- The corrected results of the test types for OQRNN, TCQR, CQRmix, PID, constant margins, earned margin and extension are already known (Extensions XI). Nothing here is a new independent test.
- Rerun: every script of the README with the corrected trips, for L0, L1, L2 and the 5 % / 10 % engine variants. The correction is applied after the planner noise is drawn, so every trip keeps its noise.
- Fixed as before: method settings (0.02, 0.08, 4, m0 = 20, W = 200), extension scale, tuned forecaster settings of the saved runs. A repeated tuning on the corrected data is reported as a check only.
- The rule for the best conformal PID learning rate and the best anytimeCP-Run variant (chosen in favour of the competitor) is applied again.
- Every number in the paper that depends on the data is replaced, also where the result gets worse for the proposed method.
### Amendment before any result of Extensions XII was read (24 Dec 2026)
- A 13th faulty trip was found while preparing the rerun: BMW i3 log TripB14 ends with one row of SOC 0.0; the row 0.1 s before reads 34.6 %, as does the overview sheet of the data set. dSOC is 50.9 pp, not 85.5 pp. Extensions XI missed it because it looked only at small and negative values. The runs just started were stopped and nothing was read from them.
- Rule S1 now covers both ends: a zero at the start (end) is replaced by the first (last) valid reading if that lies within two minutes of the start (end), else the trip is left out. Two i3 logs with charging are left out as before. Repaired 10 (9 PHEV, 1 i3), left out 3 (1 PHEV, 2 i3), 2475 trips.
- All 70 BMW i3 trips were compared with the overview sheet, and all 2408 eVED trips with the raw rows. Four further i3 rows differ from the sheet (TripA01, A16, A30, A31); the measured battery energy agrees with the logs, which are kept. No eVED trip contains a rise of the SOC above 5 pp.
- The "corrected" results of Extensions XI (12 trips) are therefore replaced as well.

## Extensions XIII: second study, drives between charges of about 80 cars (E35; 24 Dec 2026, written before any forecast on these data)
- **Why.** The main weakness of the paper is the number of test cars (nine) and the short trips. **Data:** Tao et al., eTransportation 26 (2025) 100471, Zenodo 10.5281/zenodo.16868546: charging records of cars in use with four battery types (LFP01, NMC01, NMC02, NMC03), with time, odometer and SOC at both ends of each charge. Only the feature tables (.xlsx) are read.
- **Seen so far:** file list, dates, number of charges, odometer, SOC, temperature, capacity, and the distribution of SOC use per km (median about 32 %/100 km in all types; about 5 % of the drives are far below or above). No forecast has been made.
- **Unit.** One drive = everything between the end of one listed charge and the start of the next (it can contain several trips and stops). Used only if the two charges have consecutive segment numbers in the same file. SOC use = SOC at the end of the first charge minus SOC at the start of the second. Distance = odometer difference, at least 0.5 km. Files that repeat the same car are merged and repeated drives removed.
- **Plausibility rule**, fixed now: energy use (SOC use x measured capacity x mean charging voltage) between 8 and 40 kWh per 100 km; outside this range a charge is probably missing or the odometer is wrong. The rule uses the outcome, so all results are also given without it.
- **Inputs known at departure:** planned distance (odometer distance x LN(0.05), seed 35), start SOC, battery temperature of the charge just ended, capacity of the charge just ended, hour, day of the year. No duration, speed, elevation or outside temperature exist.
- **Test.** Leave one battery type out, train on the other three. Forecaster and tuning procedure as in the main study (tuned on the training types only), three seeds. All settings of the method unchanged: tau 0.10, delta 0.05, m0 20, W 200, gamma 0.01, levels 0.02/0.08/4, y_min -10.
- **Overlap.** Many cars drive at the same time. Forecaster, scores, levels and certificate use only drives that had ended at departure; the certificate is read in order of the ends.
- **Primary outcomes.** (P1) Certified or not, and after how many drives, for each type and seed. (P2) Share of certified drives of the earned margin minus that of a constant margin with the same unused reserve (15 levels). (P3) Coverage and miss rate of the earned margin minus the baseline OQRNN, 95 % bootstrap over cars. (P4) First independent test of the certificate per car: share of cars with at least 45 drives that are certified, own certificate against the pooled margin read per car.
- **Secondary.** TCQR, CQRmix, RECAL, ACI, conformal PID (0.1), constant 0.02, long-trip extension (scale only, no group count, because nearly all drives exceed 20 km).
- One run. Everything is reported, whatever it shows. This is a different task (drives between charges, no route information) and is reported as a separate study, not mixed with the trip results.

### Results of Extensions XII (24 Dec 2026)
- The first run is reproduced exactly from the uncorrected data (difference 0.0 in coverage, miss rate, reserve and certified trips). Two separate scripts give identical corrected forecasts for all ten types. `independent_check.py` (second implementation): 0 differences.
- Development, corrected (first run in brackets where it changed): OQRNN coverage 0.818, worst type 0.640, first 20 trips 0.683, MAE 2.89; TCQR 0.909, 0.897, 0.931; earned margin certified after 0.53 of the trips (TCQR 0.41, baseline 0.07), reserve 7.80 against 7.75 pp. The Winkler score of TCQR (16.3) is not significantly different from the baseline (18.0) or from CQRmix (15.9, better).
- Tests, corrected: certified in 12 of 12 runs. Coverage gain over OQRNN +0.103, +0.139, -0.016 (not significant), +0.093 (ID.3, Born, Zoe, Tesla); it was +0.119, +0.205, -0.017, +0.095. At the same reserve the earned margin certifies 0.92, 0.89, 0.66, 0.85 and a constant margin 0.54, 0.69, 0.46, 0.74. At the same miss rate it needs 6, 13, -3 and 19 % more reserve.
- **CQRmix.** The statement of Extensions XI (CQRmix certifies more on the ID.3 and the Born) held for 12 corrected trips. With all 13 corrected the order is reversed: 0.89 / 0.92, 0.83 / 0.89, 0.48 / 0.66, 0.74 / 0.85 (CQRmix / earned). The comparison depends on single training trips; the paper reports all three states and makes no general claim.
- Settings check: the rule for the margin (27 combinations) selects the same setting. The rule for the extension now selects the scale 5 + max(m, 0) instead of sqrt(2 + max(m, 0)). The registered scale is kept; the paper says so.
- Conformal PID: on the corrected development data the rate 0.5 (source start) is closest to the target (0.900, Winkler 20.6). The paper keeps 0.1 (0.889, Winkler 16.6), the rate used in all tests, and names both.
- anytimeCP-Run: the mixture variant has the fewest trips without a bound (63 %).
- Deviation: `e23_a1_indomain.py` was changed to run its fits in parallel. The three development types without faulty trips give the same values as in the first run. Error within one type, corrected: 2.61 pp (3.03 in the first run).
- The repeated tuning (SOC_RETUNE) was not run; the forecaster settings are those of the first run.

### Results of Extensions XIII (E35, run once, 24 Dec 2026; results/drives_test)
- Files that repeat a car were merged: 80 cars, of which 79 have a usable drive (LFP01 22, NMC01 20, NMC02 19, NMC03 18). 7524 plausible drives, 7928 without the rule. The code was rehearsed on made-up SOC values; there an error in the quantile of RECAL and ACI (no training scores) was found and fixed before the run.
- (P1) Certified in 12 of 12 runs, first after 170/85/103, 207/196/251, 108/152/152, 67/66/46 drives.
- (P2) Certified drives, earned against constant at the same reserve: 0.917 / 0.590, 0.907 / 0.597, 0.836 / 0.650, 0.938 / 0.490.
- (P3) **No gain in coverage.** Earned minus OQRNN: -0.015 (CI -0.024 to -0.007), -0.017 (-0.030 to 0.002), +0.010 (-0.003 to 0.027), -0.010 (-0.018 to -0.005). Miss rate +0.017, +0.020, +0.003, +0.011 (significant except NMC02). Reserve -0.47, -0.92, +0.45, -0.39 pp. The baseline is close to its target on these data.
- (P4) 50 cars with at least 45 drives, three seeds. Pooled margin read per car: certified at some time 33 %, at the end 19 %. Certificate per car: 75 % and 67 %. Constant 0.02: 75 % and 68 %.
- Against constant 0.02: 4.4 to 5.6 pp less reserve with about the same certified drives. CQRmix certifies more on NMC02 (0.91 / 0.84) and less on the other three. The extension changes the coverage by at most 0.001.
- Without the plausibility rule: certified in 12 of 12 runs (0.86, 0.89, 0.88, 0.94); the baseline covers 0.739 on LFP01 and raises the alarm in all three runs.
- All numbers were recomputed by a separate script with its own formulas; they agree.

## Extensions XIV: adaptive certificate (24 Dec 2026, written before the run; suggested by a fourth review)
- **Question.** Does the fixed grid of bets make the certificate much slower than an adaptive betting sequence?
- **Compared.** (a) Our certificate, mixture of 19 fixed bets. (b) One-sided capital process with predictable bets of Waudby-Smith and Ramdas (approximate GRAPA): bet = (tau - m)/(v + (tau - m)^2), clipped to [0, c/(1 - tau)], with m = (1/2 + misses)/(t + 1) and v = (1/4 + sum of squared deviations)/(t + 1) from the trips before, c = 1/2 and 3/4. tau 0.10, delta 0.05 for all.
- **Known before the run.** (b) is valid if the risk of every trip is at or above tau. It has no proof for the average risk when the risk changes, which is what Theorem 1 states. No valid method can certify before trip 29 (0.9^29 < 0.05).
- **Reported.** Median trip of the first certificate and share certified within 1000 trips at a constant risk of 0, 2, 4, 5 and 7 % (4000 records). Share of records with a wrong certificate when the average risk is at the limit or above at every trip (constant; high first, then low; two levels in blocks), 20 000 records of 861 trips. First certificate on the real test records with the constant margin 0.02 (24 runs), whose bounds do not depend on the certificate.
- The certificate of the paper is not changed, whatever the result.

### Results of Extensions XIV (24 Dec 2026, results/bet_check.csv)
- Constant risk 0, 2, 4, 5, 7 %: median first certificate 45, 66, 120, 167, 542 (ours), 61, 75, 123, 169, 596 (adaptive, 1/2), 44, 62, 108, 177, 947 (adaptive, 3/4). Wrong certificates at most 3.9, 3.2 and 3.6 %. On the 24 real runs the three versions certify the same share of trips (0.882, 0.881, 0.882). The fixed grid is not overly cautious.

## Extensions XV: a further unseen type, and a check of the baseline (E36-E38; 24 Dec 2026, written before any SOC value was compared with a distance or a forecast)
- **Why.** Two reviews of an earlier version name the small number of test vehicles and a possibly weak copy of the baseline. Searched for open trip data with SOC: Audi e-tron, one car (Lanubile et al., Stanford Digital Repository, doi:10.25740/yx490wc6642, CC BY-NC-ND 4.0, 4322 drive files, Sept 2021 to April 2025); RWTH care-service fleet (doi:10.18154/RWTH-2024-01907, 6 Smart electric drive, 3 Mitsubishi i-MiEV/Peugeot iOn; needs a download by hand); Audi e-tron telematics of 3100 cars (doi:10.17632/4ptsn8pzz2.2; needs a download by hand). Simulated data were considered and are not used: they cannot show whether a forecast holds on real roads.
- **Seen so far:** file list and sizes, the hour of day of the files (the clock is UTC), and the structure of one drive file (SOC in steps of 0.1 %, one whole-number odometer value per file). Only odometer, SOC, module and pack temperature are fetched.
### E36: Audi e-tron, trips, one run
- **Trip.** Drive files that follow each other within 5 min, without a rise in SOC and without a charging file between them, are one trip (rule of the Tesla test). Start SOC = first reading, end SOC = last reading. Distance = difference of the odometer; whether the value belongs to the start or the end of a file, and its unit, are taken from the charging files and from the total energy per distance (the unit that gives 15 to 40 kWh/100 km). Kept if the distance is at least 0.5 km, that is one unit, and both SOC values and both odometer values exist. No plausibility rule on the outcome; if a trip has an SOC rise above 10 pp it is counted and reported, as in the other tests.
- **Inputs as in the other tests:** planned distance = distance x LN(0.05), planned duration = duration x LN(0.20), seed 36, noise drawn before any selection; start SOC, local hour, day of the year. No elevation, no map data. Outside temperature is not recorded: training median, as for the Zoe. Mass 2560 kg. Capacity = median of energy per SOC of the first five charging files with a rise of at least 20 pp (the BMS scale of the SOC is not documented, so the published 86.5 kWh is only a check).
- **Method.** Networks trained on the six corrected development types with the settings of the Tesla test, three seeds; TCQR, CQRmix, conformal PID 0.1, constant 0.02, earned margin (0.02 / 0.08 / 4), long-trip extension; tau 0.10, delta 0.05. Nothing is changed.
- **Primary outcomes.** (P1) Certified or not and after how many trips, per seed. (P2) Certified trips of the earned margin minus those of a constant margin at the same unused reserve. (P3) Coverage and miss rate against the baseline, 95 % bootstrap over weeks. (P4) Trips over 20 km: coverage and miss rate of the extension against the earned margin.
- Reported whatever it shows. One car: this is a further type, not a fleet.
### E37: is our copy of the baseline fair?
- Zhu et al. report 91 % coverage for a 95 % interval on a fleet of one model. Our copy is trained and tested within one type: first 70 % of the trips by time for training, last 30 % for the test with online updates, target 95 % (quantiles 0.025, 0.5, 0.975) and 90 %, settings of the final tests, three seeds. All types with at least 400 trips: PHEV 2.0 L, PHEV 1.4 L, Leaf, ID.3, Born, Tesla, and the Audi. Reported: coverage, MAE, and the MAE of LightGBM with the same inputs and the same split.
### E38: RWTH fleet, only if the files can be obtained
- Same trip rule as in the first test (split at stops or gaps longer than 5 min, at least 0.5 km, SOC within 2 min of both ends), the same inputs (outside temperature is recorded), settings and outcomes as E36, two types: Smart electric drive and i-MiEV/iOn. Capacity: usable value of the published tests.
- **Added before any distance, SOC use or forecast of E36 was read (24 Dec 2026).** (a) A drive is missing from the record if the SOC at the start of the next file is more than 1 pp below the SOC at the end of the file before; the odometer difference then covers two drives, and the trip is left out. The number is reported. (b) Time zone: America/Los_Angeles. (c) Capacity from the first five charges with a rise of at least 20 pp: 98.34 kWh (92.4 to 100.5; the SOC of the BMS ends at 96 %).
- **E37, result (24 Dec 2026, results/fair_copy.csv).** Within one type and with a 95 % target the copy covers 0.927 on average (0.884 to 0.949 on six types); Zhu et al. report 0.91. With a 90 % target: 0.870 (0.813 to 0.900). Its MAE is close to LightGBM on the same split. The copy is not weaker than the published method; the loss on unseen types comes from the change of type. The Audi is added after E36.
- **Correction of the trip builder before any forecast of E36 (24 Dec 2026).** The first listing (only counts and quartiles were read) held a trip of 1346 km in less than five hours. Rule (a) speaks of the next *file*, but the program had compared drive files only. It now also reads the SOC at the start of each charging file. The rule is applied in both directions: a difference of more than 1 pp between the end of a drive and the start of the next file, down (a drive is missing) or up (a charge is missing, after which drives can be missing too). In addition, trips with a mean speed above 130 km/h are left out, because the distance must then include another drive. None of these rules uses the SOC a trip used.

### Results of Extensions XV (24 Dec 2026)
- **E36, run once (results/etron_test, log/etron_test.log).** 4322 drive files, 3335 trips after joining; left out: 13 without odometer, 188 whose next file starts more than 1 pp higher or lower, 638 with distance 0. 2521 trips, 69 645 km, 940 over 20 km, 21 Sept 2021 to April 2025.
- (P1) Certified in 3 of 3 runs, each after 66 trips; the certificate was valid after 0.967 of the trips. The baseline was never certified and raised the alarm in 3 of 3 runs.
- (P2) At the same unused reserve a constant margin certifies 0.570, 0.754, 0.820 of the trips (seeds) against 0.957, 0.974, 0.971.
- (P3) Coverage 0.874 against 0.673 (+0.201, CI 0.189 to 0.212), miss rate 0.076 against 0.164 (-0.087, CI -0.094 to -0.080), reserve +0.66 pp. Coverage is below 0.90, as expected from the levels of the margin; TCQR and CQRmix cover 0.901.
- (P4) Trips over 20 km: the simple margin misses 0.128 (above 0.10), the extension 0.072; change of the coverage +0.070 (CI 0.057 to 0.082), of the miss rate -0.056 (CI -0.066 to -0.045), for 0.95 pp more reserve on these trips. Second test of the extension after the Tesla, same direction.
- CQRmix certifies 0.851 with fewer misses (0.052) and 0.22 pp more reserve. The constant level 0.02 certifies 0.968 with 1.20 pp more reserve.
- A second implementation written from the formulas (`etron_check.py`) gives the same first certificates, shares, miss rates and reserves.
- **E37 with the Audi:** 95 % target 0.921, 90 % target 0.852; mean of seven types 0.927 and 0.867.
- **E38 (RWTH) and the Audi fleet** were not run: both sites accept downloads only through a browser.

### E38: details fixed after the files arrived and before any SOC use, forecast or result was read (24 Dec 2026)
- **Seen so far:** read-me, columns, clock, gaps, share of missing values, number of drives and distances per car (trip tables of the owners). Nine cars, 2014 to 2016: Smart electric drive (6 cars) and Mitsubishi i-MiEV / Peugeot iOn (3 cars, the same vehicle under two brands). Care service, commuter, urban and rural car sharing. Readings every second; SOC in steps of 0.1 % (Smart) and 0.5 % (i-MiEV/iOn); the clock is CET and is used as it is.
- **Trips** are built from the raw readings with the rule and the code logic of the first test (`tum_trips.py`): moving = speed above 1 km/h; split at gaps or stops longer than 5 min; distance = integral of the speed; speed above 200 km/h and SOC of 0 or below are sensor errors and are dropped; kept if at least 0.5 km, an SOC reading within 2 min of both ends, and less than 10 % of the time without readings. The owners' trip tables are used only as a check of the distances.
- **Inputs** as in the first test: distance x LN(0.05), duration x LN(0.20), seed 38, noise drawn before the selection; start SOC; outside temperature (median during the trip, last known value if missing); hour, day. Mass 975 kg (Smart) and 1185 kg (i-MiEV/iOn). Capacity of a type = median over its cars of the energy per SOC in the first capacity test (discharge, at least 50 pp).
- **Overlapping trips.** Several cars drive at the same time. As in the study of the 79 cars, forecaster, scores, levels and certificate use only trips that had ended at departure, and the certificate is read in the order of the ends.
- **Method and outcomes** as in E36 (P1 to P4), nothing changed, three seeds, 95 % bootstrap over weeks. In addition (P5): the certificate per car for cars with at least 45 trips, second test after the 79 cars. Fair-copy check E37 also for the two types.
- One run, after a rehearsal on made-up SOC values. Reported whatever it shows. One car (Smart-1) gives a large part of the Smart trips; results are also given per car.
- **Fixed before the run of E38 (24 Dec 2026).** Trips built: 12 601 pieces, of which 1654 are shorter than 0.5 km, 1349 have gaps of 10 % or more in the readings, 191 have no SOC and 92 have an SOC reading more than 2 min away (a piece can fail several rules). Usable: 9715 trips, Smart 7583 and i-MiEV/iOn 2132. Capacity by the rule above: 17.03 kWh (six cars, 16.4 to 17.3) and 13.98 kWh (three cars, 13.4 to 15.5). The integrated speed is 7 % above the odometer on trips over 5 km (median); the rule stays the same as in the first test.
- **Program check.** `rwth_test.py` handles overlapping trips. On the first 900 Audi trips, where no trips overlap, it gives exactly the bounds of E36 for all seven methods and two seeds. The first version adapted the level of the lower end of the long-trip extension, as in the study of the 79 cars; E36 keeps this level at 0.05, and so does the program now. Rehearsed on made-up SOC values (`results/rwth_rehearsal`).
- **E38, result (24 Dec 2026, one run, results/rwth_test).** 9715 trips of nine cars.
  - P1: certified in all six runs, Smart after 67/46/46 trips and i-MiEV/iOn after 45/45/45; the certificate was valid after 0.987 and 0.936 of the trips. The baseline was certified in 2 of 3 runs on each type and lost the certificate on the Smart (0.23 of the trips); on the i-MiEV/iOn it was valid after 0.62.
  - P2: at the same unused reserve a constant margin is certified on 0.62 (Smart) and 0.84 (i-MiEV/iOn) of the trips.
  - P3: coverage +0.064 (0.053 to 0.075) and +0.041 (0.031 to 0.051) against the baseline; miss rate -0.012 (-0.018 to -0.006) on the Smart and no change on the i-MiEV/iOn (+0.001, -0.006 to 0.007). Reserve +0.05 and +0.30 pp.
  - P4: trips over 20 km (161 and 153): the extension raises the coverage by 0.085 (0.055 to 0.112) and 0.037 (0.016 to 0.060) and lowers the miss rate by 0.070 and 0.033, for 2.2 and 2.0 pp more reserve on these trips.
  - P5: nine cars with at least 45 trips, 27 records: with one certificate per type 37 % of the records are certified at the end, with one per car 74 %; the constant level 0.02 also reaches 74 %, with 19 % more reserve.
  - Not in favour of the method: at the same miss rate a constant margin needs less reserve on both types; TCQR and CQRmix are closer to 90 % coverage; CQRmix is certified almost as often on the Smart (0.985) with 0.2 pp more reserve.
  - A second program written from the formulas of the paper (`rwth_check.py`) gives the same numbers (largest difference 4e-16). The Smart and i-MiEV/iOn are now used up as test types.
- **E37, the two types added (24 Dec 2026).** Within one type and with a 95 % target the rebuilt baseline covers 0.948 (Smart) and 0.939 (i-MiEV/iOn); the mean over nine types is 0.930 (0.884 to 0.949).

## Extensions XVI: reserve rule for overlapping trips, size of misses, and uncertainty of the main comparison (24 Dec 2026, written before any of these runs; after a sixth review)

**What is known at this point.** All test types have been used and their results with the published rule are known. The runs below are therefore a repair and additional analyses, not a new independent test, and the article will say so. Only the following was computed on test records for this plan: how often the published rule left the certificate exposed (`exposure.py`, `results/exposure.csv`), and the numbers quoted in the review from released files. Nothing with the repaired rule has been run on a test record. Forecasts are kept as they are saved, except where F1 says otherwise.

**The fault.** The published level uses the spare misses h and ignores the m other trips under way. On the 79 cars the median m is 2 to 4, and after 3 to 23 % of the certified drives the drives under way could have cost the certificate. On LFP01, about two of 2.7 losses per run followed a drive with a reduced margin. The sentence that a certificate can be lost only on a trip with the largest margin is true only without overlap; the article was corrected on this date.

- **F1. Repaired rule** (`fleet_rule.py`, `tests/test_fleet_rule.py`). In the level, max(h, 0) is replaced by max(h - m, 0). With the long-trip extension, the smaller of (h - m) over all trips and (h - m) within the distance group is used. A certificate per car keeps m = 0, because a car makes one trip at a time. All other settings stay (0.02, 0.08, 4 spare misses, weight 20, window 200, tau 0.10, delta 0.05). It is applied to all eleven types. For the ID.3 and the CUPRA Born, the forecaster, the scores and the certificate now also use only trips that had ended at departure, as in the other tests with several cars (new forecasts with the same networks and settings). For the single-car types nothing can change; this is checked.
- **F2. Main method.** The long-trip extension with the repaired rule becomes the main method on all types, because the simple margin misses 11 to 18 % of the long trips on five types; the simple margin with the repaired rule becomes the comparison without it. This choice is made with knowledge of the earlier results. For a fair comparison, constant margins are run with and without the long-trip scaling at the same 15 levels.
- **F3. Size of misses.** Score of a trip = min(max(y - bound, 0) / 10 pp, 1). Severity certificate: evidence (4) with the product of (1 - b x score) in place of the misses, limit 0.05 (an average scored shortfall below 0.5 pp), delta 0.05. Scale and limit were chosen on the development types: the earliest possible certificate is trip 91, and the average score of the earned margin there is 0.003 to 0.014. Reported for every method and type: share of trips more than 5 pp above the bound, mean shortfall per trip, 95th percentile of the shortfall among the misses, and the severity certificate.
- **F4. Intervals** for the certified share at equal reserve and for the range released. 1000 bootstrap records per type; in each, margins, certificate and constant levels are computed again from the first trip. Types with several cars and 79-car types: cars are drawn. Single cars and types with fewer than five cars: calendar weeks are drawn. The number of cars is stated; an interval of a single car covers that car only. The saved forecasts are used; the online learning of the network is not repeated, and the article says so.
- **F5. Distance to the best possible rule.** Dynamic programming over (T, S) chooses the level among 0.01 to 0.15 that maximises the certified share minus a price times the reserve, for the number of trips of each type, one trip at a time, with misses drawn from the out-of-fold scores of the training vehicles. Reported: certified share of the optimum at the reserve of the ramp, and the reserve saved at equal certified share. If the gap in reserve is above 5 %, the ramp is described as an approximation and the optimum is given next to it.
- **F6. Simple schedules** at equal reserve: 0.02 for the first 100 or 150 trips and then a fixed level (0.03 to 0.10), and on/off (0.02, or 0.08 if h - m >= 1). Reported with certified share and the number of lost certificates per run.
- **F7. Departure decisions** with rule (1) for a required reserve of 5, 10 and 15 %: share of trips with an unnecessary charge, share of arrivals below the reserve, and mean size of the shortfall. Start SOC as recorded, and for every trip also 15 to 40 % in steps of 5 (trips) and 50 to 100 % in steps of 10 (79 cars).
- **F8. Cold spell.** The SOC use of all cars is multiplied by 1.2 during the four weeks that start at the middle of the record. Lost certificates, miss rate, and share of drives at which the certificate was exposed, for the published rule, the repaired rule, the constant level 0.02, and CQRmix. Forecasts are not repeated.
- **Comparators in all tables:** constant level 0.02, constant margin at equal reserve, CQRmix, TCQR. Range released is reported against the constant margin and against CQRmix, with the miss rates next to it.
- **Consequences fixed now.** If the range released on the 79 cars falls below 5 km per drive, the article leads with the guarantee and the number of lost certificates. If CQRmix is as good as the repaired rule at equal reserve, the article says so and claims only the guarantee. The statement that all runs were certified is dropped, because the constant level 0.02, TCQR and CQRmix are certified in all runs as well.
- Three seeds, as before. Every run is reported. A second program written from the formulas of the article checks F1.

### Extensions XVI: details fixed before the runs (24 Dec 2026)

The plan above was on GitHub (commit 58f8e80, 24 Dec 2026, 19:57 +05:30) before any run of F1 to F8. The details below were written after that commit and before the first run; only trip times, start SOC and planned distances were read for them.

- F1. m counts the trips that started before this trip and have not ended; m within a distance group counts those of the same group. All drives of the 79 cars are longer than 20 km, so they form one group. The certificate per car uses the long-trip scaling and the car's own count, without distance groups. The lower end of the main method has the fixed level 0.05 on all types (the 79-car runs of Extensions XIII adapted it). Trip ends of the ID.3 and the CUPRA Born are start plus duration; two cars drive at the same time on 1.6 % and 7.0 % of the departures.
- F2. The constant level 0.02 and the 15 constant levels are run with and without the scaling. The main comparison at equal reserve is with the constant margin with the scaling, because it shares every part of the method except the rule for the level.
- F3. The severity certificate counts a trip only if its bound is below 100, as the miss certificate does.
- F4. Cars drawn: CUPRA Born (5), Smart (6), the four 79-car types. A car drawn twice drives twice at the recorded times. Weeks drawn: ID.3 (2 cars), i-MiEV/iOn (3), Zoe, Tesla, Audi (1 each); the drawn weeks are put in calendar order, because the saved forecasts improve with time, and a week drawn twice follows itself. The same draw is used for the three seeds, and the seeds are averaged before the constant margins are interpolated. If no constant level reaches the certified share of the method, the reserve of the largest constant margin is used, which understates the range released; if every level reaches it, that of the smallest. The same is done for the point estimates.
- F5. Miss probability and reserve of a level come from the unscaled out-of-fold scores with the level's own quantile. The levels are the 15 constant levels.
- F6. Schedules use the long-trip scaling and are interpolated over their second level to the reserve of the main method.
- F7. A departure is approved if start SOC - bound >= reserve. Unnecessary charge: not approved although start SOC - use >= reserve. Arrival below the reserve: approved and start SOC - use < reserve. Both are shares of all trips. Shortfall: mean of reserve - (start SOC - use) over the arrivals below the reserve.
- F8. The cold spell starts at the departure of the middle trip and lasts 28 days; it is applied to all eleven types.
- Added after F1 to F3 and F5 to F8 had been read, before it was run: the main method on the six development types (their trips are treated as one after the other, as before) and on all 7928 drives without the plausibility rule. Reason: the article must not mix numbers of the old and the repaired rule. `fleet_extra.py`.
- Observation on the forecasts of the ID.3 and the CUPRA Born: they are identical to the earlier ones up to the first overlapping departure (trips 391 and 22). After it, the online network, which takes five steps with a rate of 0.01 after each trip, reacts to the order of the updates; the upper forecast then differs by 0.35 and 0.16 pp on average, with a mean signed difference below 0.05 pp.

### The study of the 79 cars is withdrawn: the source contains altered copies (24 Dec 2026)

- **How it was found.** The second program for F1 stopped at a check on LFP01. The reason was harmless (a drive between two charges can last weeks), but 1064 of the 2324 LFP01 drives turned out to start at the same second as another drive.
- **What was found** (`drives_copies.py`, `results/drives_copies.csv`). In the charging records of Zenodo 10.5281/zenodo.16868546, 205 pairs of files hold the same charges: equal length to the second and equal SOC at both ends, at one constant shift in time per pair. All 205 shifts are whole numbers of days. Odometer, temperature, voltage and capacity differ, in the pairs examined by constant factors or offsets. 68 pairs join files of different battery types. The 87 files form 38 groups; one group holds 43 files, among them all 22 of LFP01. The description of the record on Zenodo does not mention copies. We do not know why they exist.
- **What it means.** The 79 "cars" are not 79 independent cars, the same drives were counted several times, and drives of a test type were in its training data under another type. All results on these data are withdrawn: Extensions XIII (E35), the 79-car part of Extensions XIV, F1 to F8 and `exposure.py`. Our own filter for repeated files compared odometer values and therefore missed the shifted copies. The remaining 37 groups are not used either, because distances were changed in the copies and we cannot tell which files are unchanged.
- **Other data.** The same test (equal trips of two cars at one constant shift) finds no copy among the development cars, the ID.3 and CUPRA Born, and the nine RWTH cars. The Zoe, the Tesla and the Audi are single cars without repeated trips. The seven trip types were never trained on the withdrawn data.

### Results of Extensions XVI on the seven trip types (24 Dec 2026; `results/fleet/`)

- F1. The repair changes nothing measurable here, because trips rarely overlap (at most 7 % of the departures): same certified share, reserve within 0.005 pp. It has so far no test on real data in which many cars drive at the same time. No certificate was lost at a trip with a reduced margin.
- F2 and F4, main method (long-trip scaling, repaired rule). Certified on 0.93, 0.90, 0.73, 0.87, 0.97, 0.99 and 0.95 of the trips (ID.3, CUPRA Born, Zoe, Tesla, Audi, Smart, i-MiEV/iOn), first certificate after 45 to 121 trips. At the same reserve a constant margin reaches 0.74, 0.63, 0.63, 0.81, 0.86, 0.78 and 0.86. The interval of the difference excludes zero on six types, not on the Zoe (-0.005 to 0.208). Range released against a constant margin certified equally often: 0.6 to 2.4 km per trip.
- Against CQRmix: more certified trips on all seven types, with an interval above zero on four (Zoe, Tesla, Audi, i-MiEV/iOn). No clear difference in reserve, except on the Tesla, where the main method holds 2.1 km more. More misses on the Audi, the Smart and the i-MiEV/iOn.
- At the same miss rate a constant margin needs less reserve on all seven types (2 to 14 % less).
- Trips over 20 km: missed on 0.02 to 0.07 (planned distance) on six types, on 0.11 on the CUPRA Born, above the limit. A certificate for long trips alone is reached with every seed on the Tesla and the Audi, with one seed on the i-MiEV/iOn, and never on the other four.
- F3. The severity certificate is reached with every seed on all seven types, after 91 to 154 trips.
- F5. In the model with the training errors, the ramp needs 1.4 to 2.2 % more reserve than the best rule.
- F6. At equal reserve, a fixed schedule (0.02 for 100 or 150 trips, then one level) is certified less often on all types or equally often (i-MiEV/iOn, 150 trips). The on/off rule is as good as the ramp on three types (Zoe, Tesla, Audi) and worse on the ID.3, the CUPRA Born and slightly on the Smart and the i-MiEV/iOn. What matters is the condition h >= m + 1, less so the shape of the ramp.
- F7. With the recorded start SOC and a reserve of 10 %, the constant level 0.02 and the main method differ by less than 0.4 unnecessary charges per 100 trips. On short trips the smaller margin is of little use to a driver.
- F8. A cold spell of four weeks changes the certified share of the main method only on the CUPRA Born (0.90 to 0.86).
- A second program (`fleet_check.py`) gives the same numbers on all seven types (largest difference 9e-16).

## Extensions XVII: test of the repaired rule on real fleets (E39; 24 Dec 2026, written before any SOC use was compared with a distance or a forecast)

- **Why.** The study of the 79 cars is withdrawn. On the seven trip types, trips rarely overlap, so the rule for overlapping trips (`fleet_rule.py`, h - m) has not been tested on real data. This is its first test on data that played no part in finding or repairing it.
- **Data.** Status messages of 3082 Audi e-tron in the United States, March 2019 to April 2022 (doi:10.17632/4ptsn8pzz2.2, CC BY-NC-ND 4.0: only summary results are published). Each message holds a time stamp, an anonymous car, the SOC in whole percent, the odometer in whole kilometers, and a flag for "at home". The file was downloaded by hand.
- **Seen so far:** columns, ranges, number of messages and cars, gaps between messages, distances, durations and speeds of the trips, the hour of the arrivals, the number of trips in which the SOC rises, and the first twelve rows. No SOC use was compared with a distance.
- **Copies** (`audi_fleet_copies.py`). Two cars are taken as copies if they share windows of consecutive changes, so that a shift in time, odometer or SOC does not hide them: six message gaps of at least one minute in a row, or three gaps between arrivals in a row, equal to the second. Chance gives single windows. A pair with three or more is examined and one of the two cars is left out. Between arrivals, no pair shares more than one window.
- **Trips** (`audi_fleet_trips.py`). A trip starts at the last message before the odometer changes and ends at the first message with its final value. Movements with a rest of at most 5 min and no charge between them are one trip. The real departure is often not recorded, so a trip is used only if its mean speed from the last message on is at least 10 km/h (and at most 130 km/h); otherwise the car may have stood or charged unseen. Trips in which the SOC rises by 2 points or more between two messages are left out (0.8 % of the trips that pass the speed rule). They could never be counted as misses, so leaving them out is not in favor of the method. Repeated with them as a check. No rule uses the SOC a trip used otherwise. This leaves 977 262 trips.
- **Fleets.** Start: Monday 6 January 2020, 06:00 UTC. Cars that sent a message in the four weeks before (2608) are put in random order (seed 39) and divided into 10 fleets of 100 cars, 30 of 30, and 60 of 10; no car is in two fleets. The record of a fleet is its first 2000 trips by departure, at most until 5 July 2020. The time includes the first restrictions of the pandemic for the small fleets. In addition, the ten fleets of 100 are joined to one fleet of 1000 cars with 10 000 trips.
- **Type.** The e-tron is also the type of test 4 (one car, from September 2021). It is not a new type but 2500 other cars of a type that was never used for training.
- **Forecasts.** Networks trained on the six development types with the settings of all trip tests, three seeds, online updates only from trips that had ended. Planned distance = distance x LN(0.05), duration x LN(0.20), seed 39, drawn before any selection. Hour of the time stamp minus 6 h (the clock is UTC; the time zone of a car is not known), day of the year, start SOC, training median of the outside temperature, no map data, mass 2560 kg, and the net capacity of 83.6 kWh published for this model.
- **Methods.** Main method (h - m, long-trip scaling, distance groups); the same with the published rule (h); without scaling; constant level 0.02 and 15 constant levels, all with scaling; CQRmix; TCQR; the baseline. No setting is changed.
- **Unit of analysis: the fleet.** All values are averaged over the three seeds within a fleet and then over the fleets of one size; 95 % intervals by drawing fleets (10 000 draws). The fleets of 30 cars are the primary group.
- **Outcomes.**
  - P1, guarantee: share of the certified states in which misses on the reduced trips under way could cost the certificate; certificates lost per fleet; how many of them at a reduced trip; and, checked on every record, whether the certificate is ever lost before a miss on a trip with the largest margin (the theorem says never). Published rule against repaired rule.
  - P2, primary: certified trips of the main method minus those of the constant margin with the same unused reserve, taken from the curve of the same fleet.
  - P3: range released against the constant margin that is certified equally often, and against CQRmix, with the miss rates.
  - P4: coverage and miss rate against the baseline.
  - P5: trips with a planned distance over 20 km: miss rate, and how many fleets reach a certificate for these trips alone.
  - P6: share of trips more than 5 pp above the bound, severity certificate, unnecessary charges and arrivals below a reserve of 10 % with the recorded start SOC.
  - P7: trips and days until the first certificate.
- **Consequences fixed now.** If the interval of P2 includes zero for the fleets of 30, the paper does not claim an advantage over a constant margin for fleets. If the repaired rule is certified on fewer trips than the published one, or needs over 5 % more reserve, this is said where the rule is introduced. If the certificate is ever lost against the theorem, the theorem or the program is wrong and nothing is published until the cause is found.
- One run, after a rehearsal on made-up SOC values. Everything is reported. A second program checks the main numbers.

- **E39 started** (24 Dec 2026) after the plan and the programs were on GitHub (commit 1b64c06, 24 Dec 2026, 21:22 +05:30).

### Results of Extensions XVII, E39 (24 Dec 2026; one run, 681 s; `results/audi_fleets/`, `log/audi_fleet_test.log`)

- 100 fleets, 164 863 trips of 2433 cars (67 of the 2500 drawn cars have no usable trip in the record of their fleet), and the fleet of 1000 cars with 10 000 trips. Other trips under way at a departure: 0.4, 1.6, 5.7 and 55.5 on average for fleets of 10, 30, 100 and 1000 cars.
- **P1, guarantee.** Repaired rule: no breach of the theorem and no certificate lost at a trip with a reduced margin in 303 runs. Published rule (h): the condition of the theorem is violated in 165 of 303 runs; share of the certified states at risk 0.1, 0.2, 2.5 and 32 % (10, 30, 100, 1000 cars); 13 certificates lost at a trip with a reduced margin, in 11 runs. Certificates lost per fleet, repaired minus published: -0.01 (CI -0.03 to 0.00), -0.14 (-0.24 to -0.06), -0.43 (-0.90 to -0.03).
- Price of the repair: 0.3, 1.1 and 2.8 % more unused reserve, and **6.5 % in the fleet of 1000 cars**. The last value is above the 5 % fixed in advance, so it is stated where the rule is introduced. The certified share is not lower (+0.000, +0.001, +0.004).
- **P2, primary (30 cars).** Certified trips 0.938 against 0.808 for the constant margin with the same reserve: +0.131 (CI 0.115 to 0.147). 10 cars: +0.122 (0.112 to 0.133). 100 cars: +0.127 (0.105 to 0.150). Above zero in each of the 100 fleets (smallest 0.019). 1000 cars: 0.993 against 0.936.
- **P3.** Range released against a constant margin that is certified equally often: 2.2, 2.6 and 2.3 km per trip (10, 30, 100 cars). Against CQRmix: certified share +0.13, +0.09 and +0.06, but **0.6 to 1.0 km less range** per trip and slightly more misses (+0.003 to +0.007). In the fleet of 1000 cars both are certified equally often, and the main method holds 1.3 km less.
- **At the same miss rate a constant margin needs less reserve** (the main method needs 11, 9 and 8 % more). The constant level 0.02 is certified as often as the main method, with 0.74 to 0.87 pp more reserve.
- **P4.** Coverage 0.89 against 0.73 for the baseline (+0.15 to +0.17), miss rate 0.06 against 0.13. The baseline gets a certificate in 25, 22 and 60 % of the runs and keeps it on less than 2 % of the trips.
- **P5.** Trips over 20 km (planned): missed on 0.056, 0.061 and 0.057; without the scaling 0.113, 0.110 and 0.109, above the limit. A certificate for these trips alone is reached in 93, 100 and 100 % of the runs, at the median after 226 to 258 long trips.
- **P6.** Trips more than 5 pp above the bound: 0.2 to 0.3 % (CQRmix 0.4 %, constant 0.02 0.2 %). The severity certificate is reached in every run, after 91 to 214 trips. Departures: 0.1 fewer unnecessary charges per 100 trips than with the constant level 0.02 and 0.2 more than with CQRmix; arrivals below the reserve are too rare to compare.
- **P7.** First certificate in every run, after 45 to 227 trips; at the median after 85, 85 and 66 trips, that is 8.3, 1.6 and 0.5 days.
- The fleets share the model, the months and the three trained networks, so they are not independent in every respect.
- **Literature, checked again after the run (24 Dec 2026).** Two close works were not cited before: Zrnic, Ramdas and Jordan (JMLR 2021) set the level of a new test as if the tests still running had their worst outcome; Liu (arXiv:2611.22646, Nov 2026) studies conformal prediction with a hard budget of misses and the cost of keeping slack. Counting open outcomes as failures is therefore not new. New, as far as we found, is a budget that comes from an anytime-valid risk certificate, its use to release a reserve, and the fleet theorem. The article says so.
- **Check with the trips in which the SOC rises** (planned; 175 463 trips, 646 s, `log/audi_fleet_rises.log`). Certified trips 0.913, 0.935 and 0.942 (10, 30, 100 cars); gain over the constant margin with the same reserve 0.111 (0.101 to 0.123), 0.123 (0.108 to 0.140) and 0.123 (0.097 to 0.150), again above zero in every fleet. No breach of the theorem. With the earlier rule 19 certificates were lost at a trip with a reduced margin.
- **Second program** (`fleet_check.py`, all 100 fleets, three seeds, with and without scaling, 600 runs): largest difference 9e-16.
- **Computing cost.** The cost table was timed with the first version of the rule. `final_cost.py` runs this version and the rule of the article in turn in one process: the calibration step of the final rule takes 1.28 times as long (1.23 to 1.34 in 7 rounds). Its bounds agree with `fleet_core.py` exactly on the 1023 trips of the ID.3. The article gives both numbers.

## Extensions XVIII: a second fleet model (E40; 24 Dec 2026, written before any energy use was compared with a distance or a forecast)

- **Why.** All fleets of E39 drive the same model. The question is whether the results carry over to other cars, another country, and another kind of record.
- **Data.** Project My Electric Avenue (EA Technology), "Technical Data", published in January 2016 under the Open Database License 1.0, open download without an account (`my-electric-avenue-technical-data.zip`, 98 336 808 bytes, SHA-256 513145934a9c0b9bcb116a8dc3ecb4e4a07732fd2b1fcd80fff29d48cb1c0246). The cars are 24 kWh Nissan Leaf of private households and one workplace in Great Britain, May 2013 to November 2015. The telematics give, for each journey, start and stop time, distance in meters, energy in Wh, and the odometer; for each charge, the times and the battery bars (0 to 12). A web search found no earlier study that uses these trips to predict energy with an uncertainty statement.
- **Seen so far.** The description by the owner; columns and the first five rows of each file; ranges, repeated rows, distances, durations, speeds, times of departure, number of cars per month; distances against the odometer (ratio 0.999); and the energy between two charges against the battery bars, to learn what the energy reading measures. It is proportional to the bars (19.1 to 19.5 kWh for a full battery at 0 to 6 bars left), so it is the energy taken from the battery. The energy of trips was not compared with their distance, and no forecast was made.
- **Copies** (`leaf_fleet_copies.py`). No sequence of four durations, three times from start to start, three breaks, three distances, or four energies occurs in two cars. 382 932 different records of 215 cars.
- **The Leaf was a development type.** Three cars of 2013 with 485 trips in the United States are among the six development types. For this test, the forecaster is therefore tuned, trained, and given its training scores on the other five types only (`leaf_fleet_test.py prepare`; 1990 trips; learning rate 0.003, no weight decay, online rate 0.01 with five steps, that is, the settings of all trip tests except for the weight decay of 0.0001). The settings of the certificate and the margin were chosen with the Leaf among the development types and are not changed. The paper must say this and must not call the Leaf a new type.
- **Trips** (`leaf_fleet_trips.py`). Records without distance are no journeys (the car switches on for heating) and are left out. Journeys with a rest of at most 5 min are one trip. Trips under 0.5 km are left out, as in all trip tests. Trips with a mean speed below 5 km/h (921, 0.3 %) are left out, because the car then stood switched on for most of the time and the end of the drive is not known; repeated with them as a check. None is faster than 130 km/h, and none lacks an energy reading. No rule uses the energy of a trip. This leaves 324 412 trips.
- **SOC use.** The SOC is not recorded for trips. The SOC use is the energy of the trip divided by the capacity on the scale of the same readings: the median of the energy between a full charge and the next charge at 6 bars or less, divided by the share of the bars used, over all such drives without a missing trip before 6 October 2014. This gives 19.7 kWh (4911 drives) for all cars.
- **Fleets.** The 205 cars with a trip in the four weeks before Monday 6 October 2014 are put in random order (seed 40) and divided into 20 fleets of 10 cars, 6 of 30, and 2 of 100; in addition, one fleet of all cars. The sizes use the same cars, so they are not independent of each other. Every fleet is started anew on four Mondays: 6 October 2014, 5 January, 6 April and 6 July 2015. A record is the first 2000 trips by departure (10 000 for all cars), at most until the next start (13 weeks). No record of a fleet overlaps another one.
- **Forecasts.** As in E39: three seeds, online updates only from trips that had ended; planned distance = distance x LN(0.05), duration x LN(0.20), seed 40, drawn before any selection. The clock is UTC (the morning peak comes one hour earlier in summer); the hour and the day of the year are in British local time. Start SOC, outside temperature and map data are not recorded; the training medians are used. Mass 1587.6 kg, the value of the VED table for this model.
- **Methods.** As in E39, no setting changed.
- **Unit of analysis: the fleet.** Values are averaged over the three seeds and the four starts of a fleet and then over the fleets of one size. 95 % intervals by drawing fleets (10 000 draws), only for sizes with five fleets or more. **Primary group: the 20 fleets of 10 cars**, because only six fleets of 30 can be formed. All results are also given for each start.
- **Outcomes.** P1 to P7 of E39. P2, certified trips of the main method minus those of the constant margin with the same unused reserve, is the primary outcome. P6 uses start SOCs of 15 to 40 %, as in the earlier tests, because the start SOC is not recorded.
- **Consequences fixed now.**
  - If the interval of P2 for the fleets of 10 includes zero or lies below it, the abstract and the conclusion say that the advantage over a constant margin was found on one fleet model and not confirmed on the second.
  - If a run is not certified, the sentence "certified on all types and in all fleets" is changed.
  - If the repaired rule needs over 5 % more reserve than the published one in fleets of 10, 30 or 100, this is said where the rule is introduced.
  - If the baseline already covers 0.85 or more, the paper says that this data set does not show the problem of the baseline.
  - If the certificate is ever lost against the theorem, nothing is published until the cause is found.
- One run, after a rehearsal on made-up energy values (0.15 kWh/km x LN(0.25)). Everything is reported. The second program (`fleet_check.py`) checks the main numbers of all records.
- **Rehearsal** (24 Dec 2026, made-up energy values, 14 of the 116 records): the program ran through; the second program gave the same numbers (largest difference 0). The real run has not been started.

- **E40 started** (24 Dec 2026) after the plan and the programs were on GitHub (commit 3046aeb, 24 Dec 2026, 22:43 +05:30).

### Results of Extensions XVIII, E40 (24 Dec 2026; one run, 825 s; `results/leaf_fleets/`, `log/leaf_fleet_test.log`)

Values are given for fleets of 10 / 30 / 100 / all 205 cars, as means over the three seeds and the four starts of a fleet and then over the fleets.

- 116 records with 156,659 / 48,000 / 16,000 / 40,000 trips; 157,511 different trips of 205 cars. Other trips under way at a departure: 0.6 / 1.9 / 6.3 / 13.4 on average, at most 7 / 11 / 26 / 49.
- **P1, guarantee.** Repaired rule: no breach of the theorem and no certificate lost at a trip with a reduced margin in 348 runs. Published rule (h): the condition of the theorem is violated in 93 / 58 / 24 / 12 runs, 187 of 348; share of the certified states at risk 0.1 / 0.4 / 7.9 / 6.4 %; 1 certificate lost at a trip with a reduced margin. In the version without scaling, 1 certificate was lost at a trip with a reduced margin, after a miss with the full margin (fleet 10-19, July 2015); the theorem allows this, and its check found no breach.
- **The repair prevented few losses here.** Certificates lost per run, repaired minus published: -0.013 (CI -0.025 to 0.000), -0.014 (CI -0.042 to 0.000), +0.000, +0.000. Price: 0.4 / 1.3 / 3.7 / 2.7 % more unused reserve.
- **P2, primary (10 cars).** Certified trips 0.956 against 0.860 for the constant margin with the same reserve: +0.096 (CI 0.086 to 0.106). 30 cars: 0.955 against 0.881, +0.074 (CI 0.069 to 0.079). 100 cars (two fleets): 0.956 against 0.890, +0.067. All cars: 0.990 against 0.943, +0.047. Above zero in each of the 116 records (smallest 0.018). Fleets of 10 by start: October 2014 +0.092 (0.077 to 0.110); January 2015 +0.080 (0.070 to 0.090); April 2015 +0.095 (0.084 to 0.106); July 2015 +0.117 (0.092 to 0.143).
- **P3.** Range released against a constant margin that is certified equally often: 1.2 / 1.2 / 1.1 / 1.6 km per trip. Against CQRmix: certified share +0.15 / +0.14 / +0.15 / +0.03; range -0.1 / -0.2 / -0.3 / +0.2 km per trip (negative: the main method holds more back); misses +1.3 / +1.2 / +1.1 / +2.5 per 100 trips.
- **At the same miss rate a constant margin needs less reserve** (the main method needs 9 / 10 / 11 / 6 % more). The constant level 0.02 is certified as often as the main method, with 1.01 / 0.98 / 0.93 / 1.28 pp more reserve.
- **P4.** Coverage 0.88 / 0.88 / 0.88 / 0.87 against 0.83 / 0.83 / 0.83 / 0.84 for the baseline, miss rate 0.068 / 0.067 / 0.065 / 0.079 against 0.085 / 0.085 / 0.083 / 0.079. The interval of the baseline is too narrow here as well, but its upper bound alone is missed on fewer than 10 % of the trips. It gets a certificate in 32 / 38 / 38 / 100 % of the runs and holds it on 10 / 10 / 10 / 73 % of the trips.
- **P5.** Trips over 20 km (planned): missed on 0.050 / 0.050 / 0.049 / 0.070; without the scaling 0.092 / 0.092 / 0.083 / 0.086. A certificate for these trips alone is reached in 94 / 99 / 100 / 100 % of the runs, at the median after 120 / 103 / 87 / 104 long trips.
- **P6.** Trips more than 5 pp above the bound: 0.17 / 0.18 / 0.18 / 0.29 % (CQRmix 0.24 / 0.28 / 0.24 / 0.29, constant 0.02 0.11 / 0.12 / 0.12 / 0.15). The severity certificate is reached in every run, after 91 to 177 trips. Departures with 15 to 40 % (assumed): 3.1 / 3.0 / 2.8 / 3.6 fewer unnecessary charges per 100 trips than with the constant level 0.02, and 0.12 / 0.12 / 0.12 / 0.15 more arrivals below the reserve; against CQRmix -0.1 / +0.1 / +0.3 / -0.7 unnecessary charges.
- **P7.** First certificate in every run, after 45 to 197 trips; at the median after 85 / 85 / 85 / 66 trips, that is 2.4 / 0.7 / 0.4 / 0.3 days.
- **Consequences.** The interval of P2 lies above zero, so the advantage over a constant margin is confirmed on the second model; it is smaller than in the Audi fleets (10 cars: +0.10 against +0.12). Every run was certified. The repair costs less than 5 % in all sizes. The baseline covers less than 0.85. No breach of the theorem.
- The sizes use the same cars, the starts use the same cars at other times, and all share the three trained networks. The Leaf was a development type, so this is a test on other cars, another country, and another kind of record, not on an unseen type.
- **Second program** (`fleet_check.py`, all 116 records, three seeds, with and without scaling, 696 runs): largest difference 9e-16. It finds the same single certificate that the version without scaling lost at a trip with a reduced margin.
- **Software.** While the checks ran, a cleanup of temporary files deleted the Python environment used so far. The documents were then built with the main installation of the computer (same versions of numpy, pandas, scipy, torch and matplotlib); the article had the same numbers as before.
- **Check with the trips slower than 5 km/h** (planned; 156,745 / 48,000 / 16,000 / 40,000 trips; `log/leaf_fleet_test_slow.log`). Certified trips 0.956 / 0.955 / 0.956 / 0.990 (main test 0.956 / 0.955 / 0.956 / 0.990). Gain over the constant margin with the same reserve 0.095 (0.085 to 0.106), 0.073 (0.070 to 0.078), 0.068 and 0.047; above zero in 116 of 116 records. Certified runs: 348 of 348, after 45 to 197 trips. Breaches of the theorem: 0; certificates lost at a trip with a reduced margin: 1 (version without scaling 0 and 1). Price of the repair 0.4 / 1.2 / 3.9 / 3.0 %. The certificate lost at a trip with a reduced margin belongs to fleet 10-19, July 2015: at arrival 83 a trip with the full margin was missed, which left no spare miss and one reduced trip under way; that trip was missed at arrival 84. The theorem allows this. Seen after the main test, which had no such case for this method, so the article says that certificates were lost at misses with the full margin or, once, directly after one.

## Extensions XIX: check of the whole article and of the programs (28 Dec 2026, after all results were known)

- **Why.** One more complete check before submission. No setting, no rule, and no main result was changed. The two additions (Wald's test, every order of events) were made with all results known, and the article says so.
- **Third program.** The method was programmed once more from the formulas of the article only, without the existing programs: seven types (21 runs), 100 Audi fleets (600 runs, with and without m), Leaf fleets of 10, 30 and 100 cars (112 records, 672 runs). Largest difference to the saved results 9e-16. The trip programs of both fleet tests were run again on the raw files and gave the same numbers of trips; the search for copied cars gave the same result.
- **Theorem 2, every order of events** (`fleet_rule.py`, `log/fleet_rule.log`, `tests/test_fleet_rule.py`). Every order of 14 departures and arrivals, each arrival with and without a miss, at most seven trips under way, from every state with h >= r after 45, 60, 100, 200, 500 and 1000 counted trips: 158,545 states, no breach. With m ignored: 34,005 breaches in 171,127 states. In 300 random schedules with up to 25 cars: no breach, and 25,659 with m ignored.
- **Wald's test** (`bet_check.py`, `results/bet_check.csv`). For a constant risk, each of the 19 terms of the certificate is the likelihood ratio of Wald's sequential test (1945) for one smaller risk p1 against tau. One term alone was added to the comparison of Extensions XIV, with p1 = 0.02 and 0.05. Median first certificate at a constant risk of 0, 2, 4, 5, 7 %: 36, 56, 95, 155, over 1000 (p1 = 0.02) and 56, 70, 97, 139, 429 (p1 = 0.05), against 45, 66, 120, 167, 542 for the certificate. At 7 %, p1 = 0.02 certifies 26 % of the records within 1000 trips, the certificate 77 %. A well-chosen p1 is thus faster, a badly chosen one much slower; the average over 19 values needs no choice. Wrong certificates at most 4.7 and 5.0 % (allowed 5 %). The certificate of the article is not changed.
- **Success-run test.** The article now names the usual test without failures of reliability engineering: 29 trips without a miss (0.9^29 < 0.05), for one look at a number of trips fixed in advance and a constant risk. The certificate needs 45.
- **Errors in the texts, corrected.**
  1. The supplement still gave certified shares of 24 runs (0.882, 0.881, 0.882; Extensions XIV) that include the withdrawn 79-car study. They were computed again on the 21 runs of the seven types with the constant level 0.02 and the scaling: 0.911 (certificate), 0.905 and 0.910 (adaptive), 0.915 and 0.916 (Wald). The documents were also built without any file of the withdrawn study: this was the only place that used one.
  2. The ordinary Clopper-Pearson bound was said to be wrong in 18 to 30 % of the simulated records. This is true for a constant risk (26 to 30 %) and a clustered risk (18 to 21 %), but for a falling risk it is 1 to 2 %. Each pattern is now given.
  3. The article said that weeks were drawn for the intervals of the seven types. On the CUPRA Born and the Smart, cars were drawn, as planned (Extensions XVI, F4). The intervals were right, the sentence was not.
  4. Trips beyond 50 km are missed more often than those of 20 to 50 km "on all six types that have them": the Zoe has three such trips as well, none of them missed. Now "on the six types with more than three such trips".
  5. "At risk" was defined as a certified state in which misses on all reduced trips under way would end the certificate. The programs count h < r, which is slightly wider, because h looks one trip ahead. For fleets of 100 cars and m ignored, this gives 2.5 instead of 2.2 % (Audi) and 7.9 instead of 6.9 % (Leaf). The definition in the text is now that of the programs; the numbers stay.
  6. The list of steps did not name the online update of the forecaster after each trip, and the proof of Theorem 1 described the information before a trip not exactly for trips that overlap. Both are completed.
- All programs were written by the same team. A check of Theorem 2 by someone outside is still open.

## Extensions XX: reserve at equal proof, and the trips after the first certificate (28 Dec 2026)

- **Why.** Comments on the article asked three things: how much reserve the rule saves when both margins are certified equally often, why one should not simply keep the constant level 0.02, and what happens on the trips after the certificate, because the certificate refers to the past. All records had been used before, so this is a description of known tests and not a new test. The method, the settings, and all earlier results stay as they are.
- **Point 1, reserve at equal proof** (numbers seen before this was written). Saved share = 1 - reserve of the earned margin / reserve of the constant margin with the same share of certified trips. For the seven types it has been in `results/fleet/boot.csv` (column `saved`) since Extensions XVI, but was not reported. For the fleets: the same ratio for each fleet, averaged over seeds and starts, then over the fleets; 95 % interval from 10,000 draws of the fleets, for five fleets or more. The miss rate of that constant margin is given next to it.
- **Point 2, trips after the first certificate** (written before the numbers were computed). Program: `after_certificate.py`, on the saved forecasts. Later trips of a run: all trips that start after the end of the trip that brought the first certificate of the method. Methods: earned margin, constant level 0.02 with the scaling, CQRmix, baseline. Measures for each run: number of later trips; share of misses among them; the same for the first 100 later trips; the upper limit of the certificate computed from the later trips alone, at the end of the record (95 %; the count starts again at the first certificate). Averages as in the article: seeds and starts first, then fleets. Reported in any case: the share of runs with a miss rate above 10 % on the later trips, the share of runs whose upper limit from the later trips alone is not below 10 %, and the number of runs without a first certificate, which have no later trips. Intervals of the miss rate of the earned margin: draws of the fleets as in point 1; for the seven types the 1000 draws of cars or weeks of Extensions XVI, F4, with the first certificate computed again in each draw.
- **Results, point 1** (`results/after/same_proof.csv`). Saved reserve on the seven types: ID.3 13 % (5 to 19), CUPRA Born 16 % (6 to 17), Zoe 9 % (-1 to 13), Tesla 9 % (8 to 17), Audi 22 % (19 to 25), Smart 26 % (13 to 30), i-MiEV/iOn 25 % (12 to 29). Audi fleets of 10 / 30 / 100 / 1000 cars: 16.9 / 19.2 / 16.7 / 22.2 %; Leaf fleets of 10 / 30 / 100 / 205 cars: 22.1 / 21.5 / 19.8 / 29.5 %. The price: 5 to 8 % of the trips are missed instead of 2 to 3 %.
- **Results, point 2** (`results/after/runs.csv`, `intervals.csv`, `log/after_certificate.log`). Miss rate of the earned margin on the later trips: 0.056 to 0.083 on the seven types, 0.062 to 0.079 in the fleets; highest value of the 672 runs 0.084, so no run above 10 %. The upper limit from the later trips alone is below 10 % in all runs except the three of the Zoe (254 to 289 later trips; 0.114 on average, highest 0.124). First 100 later trips: more than 10 misses in 1 of 672 runs (14; Audi fleet 100-10). Baseline: certified at some time in 83 of 300 runs of the Audi fleets of up to 100 cars, with more than 10 % misses on the later trips in 82 of them; in the Leaf fleets in 125 of 348 runs, 8 of them above 10 %. Runs without a first certificate: none for the earned margin, the constant level and CQRmix.
- **Check.** A second program without shared code gave the same first certificates, later trips, miss rates and limits (39 runs of the earned margin, all 672 of the baseline) and the same saved reserve; largest difference below 1e-15.
- **In the article:** abstract, comparison with constant margins, a new part and table on the trips after the first certificate, and a paragraph on the constant level 0.02. The equal-reserve comparison named in the plans of the fleet tests stays the main comparison and stays in the abstract. The figures on the first 40 trips and on trip distance moved to the supplement.

## Extensions XXI: independent group, multiple tests, risk limits, route errors, event tests (28 Dec 2026, written before any number below was computed)

- **Why.** A checklist from an outside reader. All records were used before, so nothing here is a new test. The method and its settings do not change. Whatever comes out is reported.
- **Point 1, independent group.** The scaling and the distance groups were chosen with the ID.3 and the CUPRA Born as additional development data (Extensions VIII). The other five types (Zoe, Tesla, Audi, Smart, i-MiEV/iOn) played no part in that choice. (Correction of 29 Dec 2026: this holds for the settings. That the version with the scaling became the main method was decided later, with the results of all seven types known; Extensions XVI, F2.) For these five and, separately, for all seven: coverage, miss rate, certified trips and unused reserve of the baseline, CQRmix, the constant level 0.02 and the earned margin; gain in certified trips at equal reserve; reserve saved at equal certified trips. Main form: mean over the types, each type with the same weight. Second form: all trips pooled. 95 % intervals: the 1000 draws of `results/fleet/boot.csv`, which were made independently for each type; draw b of the group is the mean of the draws b of its types. The types themselves are not drawn, so the interval holds for the recorded vehicles.
- **Point 2, several tests at once.** p-values with the correction of Holm. Seven types: two-sided from the 1000 draws, 2 (1 + number of draws on the smaller side of zero) / 1001; one family of seven for each of three quantities (gain at equal reserve, reserve saved, certified trips against CQRmix). Fleets: exact two-sided sign-flip test over the fleets (100,000 random flips if there are more than 20 fleets), one family for all groups with at least five fleets, for the gain and for the reserve saved.
- **Point 3, other risk limits.** The scaled rule with tau = 0.05, 0.10, 0.15 on the seven types and on the primary groups of both fleet tests. (a) Miss levels kept, 0.02 to 0.08. (b) Miss levels in proportion to tau, 0.2 tau to 0.8 tau. Reported: trip of the first certificate, runs without one, certified trips, miss rate, unused reserve. tau = 0.10 must give the saved results.
- **Point 4, route errors on the seven types** (`route_errors.py`). The planned route is the driven route with errors, not the output of a navigation system. So far larger errors were tested on the development types only. The networks are trained as before; the planner inputs of the test trips change, and with them speed, physical estimate, distance group and all forecasts. The errors of the article (sigma 0.05 for distance, 0.20 for duration) are kept as drawn and multiplied by:
  1. `main`: 1; must reproduce the saved forecasts.
  2. `random, large`: further errors so that sigma is 0.15 (distance) and 0.35 (duration), and a constant factor per car with sigma 0.10 for both.
  3. `random, very large`: sigma 0.30 and 0.50, and a factor per car with sigma 0.10.
  4. `always 10 % short`: planned distance and duration times 0.9.
  5. `always 20 % short`: times 0.8.
  6. `always 20 % long`: times 1.2.
  7. `duration 30 % short`: duration only, times 0.7 (congestion that the planner does not know).
  8. `detour on 10 % of trips`: on randomly drawn trips the driver leaves the route and drives 1.5 times the planned distance and duration (planned values divided by 1.5).
  9. `detour on 20 % of trips`: the same on 20 %.
  10. `20 % short from the middle on`: times 0.8 for the second half of the record.
  Added after the averages of all ten cases had been read, because an average can hide it: in cases 8 and 9, the miss rate of the trips with a detour alone.
  Methods: baseline, CQRmix, constant level 0.02 with the scaling, earned margin. Measures: coverage, miss rate, first certificate, certified trips, lost certificates, unused reserve, miss rate on the trips after the first certificate. Random numbers: seed 2026 plus the number of the type.
- **Point 5, event-driven program** (`online_margin.py`). The rule once more as a small object that receives one departure or arrival at a time and whose state can be saved and restored. It must give the bounds of `fleet_core.py` on the saved records. The new tests of the repository use it: empty record, first trip, consecutive misses, limits of the 200-trip window, trips with the full range, equal times, save and restore, extreme SOC values, distance groups.
- **Point 6, end-to-end check.** Raw files to trip tables, training and forecasts, evaluation, tables of the article: each step is run again where the installed programs allow it, and compared with the saved files. Steps that could not be run again are named.

### Results of Extensions XXI (29 Dec 2026; `results/robust/`, `log/robust.log`, `log/route_errors.log`, `log/repeat_check_*.log`)

- **Point 1.** Five independent types, mean of the types: coverage 0.886 against 0.800 for the baseline (difference 0.086, CI 0.075 to 0.100), miss rate 0.066, certified trips 0.90 (CI 0.88 to 0.93). Gain at equal reserve 0.11 (CI 0.06 to 0.17), reserve saved at equal certified trips 18 % (CI 15 to 21), extra reserve at equal misses 9 % (CI 6 to 13). All seven: 0.887, 0.064, 0.91; gain 0.15 (0.09 to 0.18), saved 17 % (14 to 19). The gain is smaller on the five types than on the ID.3 and the Born (0.23); the saved reserve is larger (15 % there).
- **Point 1, limit of the word independent.** No setting was chosen with the five types, but the version with the scaling was made the main method with their results known (Extensions XVI, F2). Without the scaling and against a constant margin without it (`results/fleet/compare.csv`), the gain on the five types is 0.21 and the saved reserve 26 %, so the advantage does not come from that choice. The article says both.
- **Point 2.** Gain and saving stay significant on six of seven types (Holm, p up to 0.016; Zoe 0.078). **Certified trips against CQRmix: significant on two types instead of four** (Zoe 0.028, i-MiEV/iOn 0.036; Tesla 0.18, Audi 0.10). The article now says so. Fleets: p < 0.01 in all groups with at least ten fleets; six Leaf fleets of 30 cars 0.06, not significant.
- **Point 3.** Certified in all runs. Median first certificate with levels in proportion, tau 0.05 / 0.10 / 0.15: seven types 209 / 45 / 30, Audi 30 cars 243 / 85 / 29, Leaf 10 cars 136 / 85 / 56. With the levels kept, tau = 0.05 is reached late and lost often. tau = 0.10 gives the saved results. With other limits, two certificates were lost at the end of a reduced trip (Audi 30-07, seed 0, tau 0.15 in proportion; Leaf 10-19 October 2014, seed 1, tau 0.05 kept); the check of Theorem 2 on both runs found no breach.
- **Point 4.** All 210 runs of the earned margin certified, at the latest after 211 trips. Means over the types in all ten cases: coverage 0.886 to 0.889, miss rate 0.063 to 0.066, certified trips 0.89 to 0.91, reserve 3.46 to 5.80 pp. **The trips with a detour are missed often:** 29 % of them with detours on 10 % of the trips, 22 % with detours on 20 % (constant level 0.02: 14 and 9 %). The article names this as a limit. Case `main` gives the saved forecasts exactly.
- **Point 5.** Same bounds as `fleet_core.py` on nine saved and 20 made-up records, difference 0. 71 tests pass.
- **Point 6.** All ten trip tables were built again from the raw files and are identical to the saved ones. Networks trained again: six development types, seven test types, 8 Audi and 16 Leaf records, three seeds each; difference 0 in all forecasts and scores.
- **Found on the way: folds depended on the version of scikit-learn.** `GroupKFold` of version 1.4.2 orders groups of the same size in another way than 1.9.1, with which the paper was made, and gave other training scores. The rule is now written out in `folds.py` and gives the saved scores with both. With the scores of the other folds and the same forecasts, the largest changes on the seven types are 0.008 (certified trips), 0.001 (coverage), 0.0002 (miss rate), 0.02 pp (reserve).
- **Not run again:** the development comparisons with LightGBM, NGBoost, CatBoost and EBM, because these packages are not installed on the computer used now. The bootstrap draws were not made again.
- **In the article:** seven types in two groups with the mean of the five, Holm correction, other risk limits and route errors, a limitation on planned routes.
- **Presentation (29 Dec 2026).** After a look at papers published in the journal, the article was shortened: nine figures and five tables instead of four and nine. The tables on equal reserve, on fleet comparisons, on later trips and on route errors are in the supplement, and three figures were drawn from the saved results (`paper/make_figures_results.py`). No result changed.

## Extensions XXII: routes of a route planner instead of simulated errors, and the DEVRT trips (29 Dec 2026, written before any planned route was computed)

- **Why.** In all tests so far the planned route is the driven route with simulated errors. eVED is the only data set used here with positions, so a planner can be asked there what it would have planned. The method and its settings do not change. Whatever comes out is reported. Seen before writing: the number of samples and trips and the range of the positions in eVED; the number of roads in the map; column names, one planned route, and the first, middle and last row of two trips in DEVRT (SOC 81 to 67 and 87 to 79).
- **Map.** OpenStreetMap as of 1 May 2018 (Overpass API, `[date:"2018-05-01"]`), 42.17 to 42.38 N, 83.87 to 83.61 W, all roads for cars. The trips are from November 2017 to November 2018.
- **Planner** (`route_plan.py`). Fastest route on a graph of road segments with one-way roads and turn restrictions. Speeds, traffic light and turn penalties are the published values of the car profile of OSRM (v5.27.1); none is tuned to the trips. No traffic, no history: the planner knows only the map. Private roads can be used at a tenth of their speed. Start and end are the first and the last recorded position, set on the nearest road within 100 m; both driving directions are allowed.
- **Trips left out, decided here:** (a) round trips and near round trips, start and end less than 300 m apart, because the end does not say where the driver went; (b) trips with a gap in the record of more than 30 s and more than 500 m, because the car left the recorded area; (c) no road within 100 m or no route. Everything else stays, also trips on which the driver stopped or drove around: the share of trips driven more than 1.5 times the planned distance is reported.
- **R1, size of the errors.** Driven over planned distance, and driven over planned duration: median, spread (half the distance between the 16th and the 84th percentile of the logarithm), 5th and 95th percentile, shares above 1.1, 1.2 and 1.5; spread of the medians of the cars. Compared with the assumed errors (0.05 for the distance, 0.20 for the duration). By trip length (up to 5 km, 5 to 20, above 20).
- **R2, development types with the planner's routes.** The five eVED types, each left out in turn (the BMW i3 has no positions and stays in training only). Networks with the reduced inputs of the seven test types (no elevation, no map attributes), settings and seeds of each type as in `clean_run.py`; updates only from trips that had ended. Three versions on the same trips:
  - A `simulated`: planned values with the simulated errors, in training and test.
  - B `planner in the test` (**main version**): networks as in A, the test trips get distance and duration of the planner. This is the case the article speaks of: errors that were not met in training.
  - C `planner in training and test`: training trips with a planned route get it too, the others keep the simulated values.
  Methods: baseline, CQRmix, constant level 0.02 with the scaling, earned margin. Measures as in Extensions XXI, point 4, with the misses on trips driven more than 1.2 and 1.5 times the planned distance. These types were used to develop the method, so this is a check of the inputs and not a test on unseen types.
- **R3, seven test types with the measured errors.** One more case in the program of Extensions XXI: `measured planner errors`. For every car of the test one eVED car with at least 20 usable trips is drawn, and for each trip one of its trips (with replacement) from those in the same class of driven distance (up to 5, 5 to 10, above 10 km; if the car has none in the class, from all cars). Its pair of errors (distance and duration together) replaces the simulated one. Seed 2026 + 100 + number of the type. Drawn once.
- **R4, DEVRT** (Arregui et al., Data 2026, 11, 91; CC BY 4.0). 58 trips of two types, Nissan Leaf e+ and Dacia Spring, 29 each, routes planned beforehand. The networks of the seven test types, three seeds, unchanged. Planned distance: length of the published planned line. No planned duration is given: duration x LN(0.20), seed 41, drawn before any selection. Capacity and mass: 59 kWh and 1730 kg, 25 kWh and 1000 kg (rounded public values). Outside temperature: first value of the log (Leaf), the value of the weather service or of the Leaf on the same journey (Spring). SOC: first and last valid reading. Trips with a missing SOC at either end are left out and counted. Each type is one record in time order.
  Reported: driven over planned distance, coverage, misses, reserve, and the upper limit of the certificate after the last trip. **29 trips cannot give a certificate** (45 without a miss are needed), so no certificate is claimed or expected, and the two cars drove the same journeys at the same time, so the two records are not independent.
- **Added after a look at the inputs of DEVRT and before any forecast for it:** the log of trip 025 of the Spring ends after 17.8 km, whereas the Leaf drove 28.7 km on the same journey; the trip is left out, which leaves 28 trips of the Spring and 29 of the Leaf. The time stamps of most logs hold only minutes and seconds: the duration is the sum of the steps between the rows, and the hour of the Spring is that of the Leaf on the same journey. Local time is UTC + 2 h.
- **Added after R1 and before R2 to R4:** nothing in the rules was changed. R1 found 2335 usable trips (58 round trips, 12 without a route, 3 with a gap).
- **Rules for the article.** The result goes into the article if R2 B or R3 is better *or* worse than the simulated case. If a run of the earned margin has no certificate or misses more than 10 % after its first certificate, this is said in the article.

### Results of Extensions XXII (29 Dec 2026; `results/route/`, `log/route_plan.log`, `log/route_planner_*.log`, `log/devrt.log`)

- **R1.** 2335 of 2408 trips usable. Driven over planned distance: median 1.00, spread 0.048 (assumed 0.05), 5 to 95 % 0.86 to 1.40, 8 % above 1.2, 4 % above 1.5. Duration: median 1.12, spread 0.32 (assumed 0.20), 5 to 95 % 0.74 to 2.55. The assumed error of the distance fits the typical trip; the duration is less certain than assumed, and both have long tails that the assumed errors do not have. All 12 usable trips above 20 km were driven far more than the direct way.
- **R2.** Earned margin, mean of the five types: coverage 0.908 (A), 0.907 (B), 0.906 (C); miss rate 0.046, 0.049, 0.050; certified trips 0.63, 0.56, 0.62; reserve 10.1, 13.5, 13.7 pp. Leaf, PHEV 1.4, 1.5 and 2.0 certified in every run (B: after 45 to 136 trips), later misses at most 0.074. **The PHEV 1.8 (82 trips) was never certified in B and C, and in one of three runs in A.** Trips driven more than 1.5 times the planned distance: missed by 17 to 76 % in B.
- **R3.** All 21 runs certified, after 45 to 168 trips (article: 45 to 121). Coverage 0.890, miss rate 0.062, certified trips 0.87 (article 0.91), later misses at most 0.086, no certificate lost at the end of a reduced trip. **Reserve 9.03 pp instead of 3.52** (constant level 0.02: 12.17). Trips driven more than 1.5 times the planned distance: missed by 16 to 73 %. The draw gave the Audi and the ID.3 a car with many such trips (35 and 20 % of their trips).
- **R4.** 57 trips. Driven over planned distance 0.93 to 1.10, spread 0.034 (Leaf e+) and 0.022 (Spring). Earned margin: no miss, coverage 0.99 and 0.96, proven limit 0.149 and 0.154, no certificate, as expected. The baseline missed one trip in one run: the test does not separate the methods.
- **Checks.** The scoring function gives the saved values of the seven types with the saved forecasts (largest difference 9e-16). Planned routes: never shorter than the straight line; positions 4.5 m from the road at the median, 48 m at most. New tests for the planner on a small made-up map (`tests/test_route_plan.py`).
- **Faults on the way.** The first start of R2 stopped with an error in an import before any result; it was started again without a change of the rules.
  The planner could not return to a point behind the start on the same one-way road; a new test found this after R1 to R4. Corrected and all routes computed again: no route changed.
- **In the article:** a paragraph in the further checks, one more row in the figure of the route errors, a changed limitation on planned routes; tables in Section S13 of the supplement.

## Extensions XXIII: the smallest certified margin of Trakas et al., a certificate at departure, planning formula (29 Dec 2026, written before any number of points 1 and 2 was computed)

- **Why.** Comments of a reader. (a) The article said that no earlier method decides how much reserve the evidence allows to release. This is wrong: Trakas et al. (arXiv:2610.23746) test a grid of margins at the same time and use the smallest certified one. (b) The certificate counts finished trips only. All records were used before, so nothing here is a new test. The method does not change.
- **Point 1, smallest certified margin** (`smallest_margin.py`, saved forecasts of the seven types and of all fleets of both models). Candidates: the constant levels 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.06, 0.07, 0.08, 0.10, 0.12, 0.15, with the scaling and the calibration of the article. For each candidate, the misses that it would have had on the trips that have ended are counted; it is certified if the test of the article (tau 0.10, delta 0.05) is passed for the type and for the distance group. Their test uses the same family of bets, so the test of the article replaces theirs. A departing trip gets the highest certified level, that is the smallest certified margin, and the full margin of 0.02 as long as there is none. Trips under way are not looked at, as in the paper. Two versions:
  - `kept`, as published in its Section IV: a candidate stays certified after it was certified once. **Main version.**
  - `current`: it must be certified after the last ended trip.
  Not taken over: the limits on the change of the risk (their Section V), because they need constants that are not known here, and the restarted tests that go with them.
  Measures: those of Extensions XXI with the certificate of the bounds really used; lost certificates; states at risk; misses after the first certificate; gain over a constant margin with the same reserve. Differences to the earned margin for each type and, for the fleets, with intervals over the fleets (10,000 draws). **If this rule is better than the earned margin in a measure, the article says so.**
- **Point 2, certificate at departure.** Corollary to Theorem 1: index the trips by their departure and let p'_t be the probability of a miss given everything known at the departure and the outcomes of all trips that left before. Then, with probability at least 1 - delta, at all times the mean of p'_t over all trips that have left is below the limit computed with every open trip counted as a miss. The stricter certificate holds if K(S + m, T + m) >= 1/delta, m being the open trips with a bound below 100. If the rule of the article releases reserve (h >= m + 1), it holds with the departing trip included: K(S + m + 1, T + m + 1) >= K(S + h, T + 1) >= 1/delta. Reported for the earned margin, the constant level 0.02 and CQRmix: share of departures (departing trip included) and of arrivals at which it holds, and its first time; any departure with released reserve at which it does not hold would be an error.
- **Point 3, planning formula** (known before this was written). N = ln(1/delta) / [p ln(p/tau) + (1-p) ln((1-p)/(1-tau))] for a constant risk p, against the median of the first certificate in 4000 simulated records for tau = 0.05, 0.10, 0.15: within 6 % for p from 0.3 tau to 0.7 tau; at p = 0 it gives 28 instead of 45. The mean is about 20 % above the median.
- **Added after the results of points 1 and 2** (`departure_sim.py`): a simulation of the case for which the corollary is meant. 4000 records of 600 trips, risk of exactly 10 % at each departure, missed trips three times as long. Ordinary certificate issued at some time in 11.0 % of the records (it is right about the finished trips, but it must not be read as the risk at departure), certificate at departure in 0.03 %.

### Results of Extensions XXIII (29 Dec 2026; `results/margin/`, `log/smallest_margin.log`)

- **Point 1.** Seven types, means: certified trips 0.91 (earned), 0.65 (kept), 0.88 (current); miss rate 0.064, 0.073, 0.052; reserve 3.52, 3.53, 3.68 pp; gain over a constant margin 0.15, -0.04, 0.04. Later misses above 10 % in 6 of 21 runs with the published rule (ID.3 twice, Zoe three times, Smart once), in none with the other two. Audi fleets of 30 cars: 0.94, 0.93, 0.94; reserve 3.61, 3.83, 3.87 pp; certificates lost at the end of a reduced trip 0, 0.57, 0.31 per run. **Where the other rule is better:** the current version misses fewer trips everywhere and is certified almost as often; with 1000 Audi both versions, and with 100 and 205 Leaf the published version, hold up to 3 % less reserve than the earned margin.
- **Point 2.** The certificate at departure held at all 1,053,843 departures with released reserve. Earned margin, share of departures / arrivals after which it is valid: seven types 0.86 / 0.90 (ordinary certificate 0.91), Audi 30 cars 0.89 / 0.91 (0.94), Audi 100 cars 0.85 / 0.86 (0.94), Leaf 10 cars 0.93 / 0.95 (0.96).
- **Checks.** The programs give the saved results of the earned margin and of CQRmix (largest difference 9e-16). A second program with a plain event loop gave the same five measures on four records (Zoe, CUPRA Born, Audi 30-01 and 100-02) for both versions, largest difference 9e-16. New tests: `tests/test_departure.py`.
- **Other corrections after the same comments.** (1) The sentence that no method decides how much reserve may be released is replaced. (2) The proof of Theorem 1 for overlapping trips now states what is known before the end of a trip. (3) "Not used to choose any setting" is now "not used to tune the margin", because the choice of the main version was made with all results known. (4) The 18 % is the mean over five types of the share saved; in the mean reserve it is 14 % (3.87 against 4.50 pp). Both are given. (5) The 2408 eVED trips include one with a faulty SOC that is not among the 2407 of the table. (6) About 30 % of the raw Audi trips (431,416 of 1,416,315) had been left out for an unclear departure; so far only the supplement said so. (7) DEVRT is in the data table, with the statement that its owner asks for; the readme of the data names the licence CC BY-NC-SA 4.0 and the article about it CC BY 4.0. (8) The claim about the 99 % intervals of Huang et al. was checked in the full text (Table 5: 69.8 to 71.2 %) and stays. (9) Wrong section numbers and "has been used" (now "proposed") corrected.
- **Not done:** a further test on a new type with many cars; no such public trip logs were found.
- **Correction to point 1 (29 Dec 2026, after a further comment).** The plan above calls `kept` "as published in its Section IV". This is not a fair name for the rule of Trakas et al.: their Section V checks at every decision that the risk cannot have risen too much since the test, before a certified margin is used. This check needs constants that are not known here and was left out. Both versions are simplified forms; article, supplement and README now say so. No number changes.
- **Addition to the simulation of point 2.** Other trips under way at a departure: 11.7 on average in the simulation, 1.6 in the Audi fleets of 30 cars and 5.7 in those of 100. The simulated case is much busier than the data. The 11.0 % do not contradict Theorem 1, which is about the risk of the finished trips.

## Extensions XXIV: outcomes become known at the end of a trip, also in development (29 Dec 2026, written before any corrected run; after a code review)

- **The fault.** `_b3_online()` learns from trip n directly after its forecast and then goes to the next departure. If another car leaves before trip n has ended, the network has already used an outcome that was not known. The same holds for `online_capacity()`, for the calibrators and for the certificate in development, which all go through the trips in the order of departure. It is the rule of the original protocol ("a method may use the true dSOC of trips 1 ... n-1"), which is too wide when trips overlap.
- **Where it matters.** Found by counting, before any run: in development, 37 of 2475 trips leave while an earlier trip of their type is still under way (i3 2, Leaf 7, PHEV 1.4 L 13, 2.0 L 15, 1.5 L and 1.8 L 0), never more than one. The tuning of the learning rate and of the number of steps uses the same order. **Not concerned:** the forecasts, calibrators and certificates of the seven test types (since Extensions XVI, F1, and Extensions XIV) and of all fleets, which wait for the end of each trip; their networks are trained offline on the development types. They would change only if the tuned settings change.
- **Online information-availability rule** (replaces the sentence of the first plan, which stays above as it was written). A forecast is issued at the departure of a trip. Its measured energy use and dSOC become available only when the trip has ended. Before a forecast at time t, all outcomes with an end at or before t are processed, in the order of the ends; trips still under way are not used. At equal times, arrivals come before departures; departures at the same time keep the order of the list. The rule holds for the held-out type and for the inner simulations with which the learning rate and the number of steps are chosen. The last hidden layer of the baseline is thus updated after the outcome of a trip has become available at its arrival, not "after every target trip".
- **End of a trip.** Start plus recorded duration in the development data, the ID.3, and the CUPRA Born; recorded end or start plus duration in the other sets. The planned duration, which carries the planner error, is never used for this. Two pairs of i3 logs overlap in their recorded times although they come from one car; the later outcome rule is applied to them as well.
- **Runs.** (1) Settings chosen again from the training types only (offline learning rate and weight decay, online learning rate and steps), all input levels and both data sets with engine use. (2) Forecasts of the six types, three seeds, central and federated, also with the raised use. (3) All calibrators, certificates, the 27 combinations of the margin, decisions, and figures of the development part. (4) Test with the routes of the route planner on the development types. (5) If a setting changes, the tests on the seven types and the fleets are repeated with it; if not, they stay as they are.
- **Checks.** With the old order (`SOC_TRIP_ORDER=1`) the programs must give the saved results exactly. New tests: overlapping trips, a trip that ended before, equal times, no overlap, and the same events in one batch or one by one.
- Whatever changes is reported. The old results are kept in `results/before_xxiv/`.

**Results (29 Dec 2026).**
- Check: with the old order, all six types give the saved forecasts exactly (largest difference 0.0). The new tests pass (8 tests, one of them for the package `socbench`, which had the same fault and is corrected); with the old order, 5 of the first 7 fail, as they should.
- Settings: the learning rate (0.01) and the number of steps (5) of the online update are the same in all 30 cases. The offline settings change for some folds; for L1, for two: held-out PHEV 1.5 L from (0.003, 0) to (0.003, 0.0001) and PHEV 1.8 L from (0.001, 0) to (0.003, 0.0001). The cause is the 13 trips corrected on 28 Dec, not the order: with the uncorrected trips the old settings come out again. The settings of the seven test types (all six development types, inputs without elevation) and of the Nissan fleets (five types) do not change, so these tests are not repeated (run 5).
- Effect of the order alone (old settings, L1, means of the six types): coverage of the baseline 0.8183 -> 0.8174, miss rate 0.1001 -> 0.1016, Winkler 17.96 -> 17.99; TCQR 0.9087 -> 0.9086, 0.0441 -> 0.0442, 16.29 -> 16.31. Largest change of the coverage of one type: 0.005.
- Order and new settings: baseline 0.8046, 0.1109, 19.54; TCQR 0.9104, 0.0436, 16.32. The baseline becomes worse, mainly on the PHEV 1.8 L (coverage 0.640 -> 0.556). This favors our method. The new settings are kept because the rule for choosing them was fixed before and uses the training types only; the paper states the share of the gain that comes from them (14 %) and the coverage of the baseline with the old settings.
- Margin: 0.02/0.08/4 and 0.02/0.10/4 are tied (certified trips 0.5225 both). The tie is broken towards the smaller level, as in the first selection. The setting stays. Certified runs 13 of 18 (before: 14).
- Routes of the route planner in development: mean miss rate of the five types 0.0487 with the planned routes (before: 0.0491) and 0.0464 with simulated errors (before: 0.0456); the PHEV 1.8 L (82 trips) is now not certified in any run (before: one of three with simulated errors).
- Rows of the test types in all files: equal to the earlier ones (largest difference 4e-15 from writing the files again).
- **LightGBM and NGBoost** (repeated later the same day, lightgbm 4.7.0, ngboost 0.6.1, scikit-learn 1.9.1): with the old order, SCP, CQR, WCP, ACI, RECAL, and both families with all calibrators give the saved values exactly (largest difference 0.0). With the corrected order, the largest change of a mean coverage is 0.0002 (RECAL, 0.9033 -> 0.9035); the first certificate of NGBoost with TCQR on the PHEV 1.4 L comes at trip 152 instead of 136.
- **Not repeated:** the stacking ensemble (two of its ten models, CatBoost and InterpretML, were not installed). With its own three inputs it uses neither the capacity estimate nor an outcome of the new type and is not affected; with our inputs, its capacity input still follows the old order. The historical tables (ten seeds, first run) are not repeated either. The supplement says so.
- Theorem S1 was stated and proven for trips that do not overlap. With at most M other trips under way, the bound is (1 - alpha/2 + (M+1) gamma)/(gamma T). Corrected in the supplement and in THEORY.md; the article uses the theorem for no result.

## Extensions XXV: checks after a further review (30 Dec 2026, written before any of these runs)

The method, its settings, and the main tests are not changed. All of these analyses are made after the tests and are called so in the paper. Whatever comes out is reported.

- **V1 Size of the misses.** Seven types and both fleet tests, saved bounds. The severity certificate uses the shortfall capped at 10 pp and says nothing about the uncapped mean. Reported without a cap: largest shortfall, 95th and 99th percentile, once over all trips (a trip within its bound counts as 0) and once over the missed trips only. Methods: OQRNN, CQRmix, constant 0.02, earned margin; three seeds.
- **V2 Bound computed again when the route changes, recorded trips.** The eVED trips with a planned route (five development types; not a test on unseen types), networks and calibration of the case "planner in the test" (Extensions XXII, R2, corrected order). While the car drives, the remaining fastest route from its position to the recorded destination is computed after every 500 m. A change is noticed when driven distance plus remaining route is more than 1.2 times the plan in use and at least 0.5 km longer. Then the bound is computed again: SOC used so far (battery reading) plus the bound of the remaining route as a trip of its own, with the network, the scores, and the miss level of the departure. The new plan replaces the old one, so later changes can be noticed too. The certificate, the learning, and the scores keep the bound of the departure. Compared: bound of the departure, after the first, and after the last recalculation; miss rate, trips more than 5 pp above, unused reserve; for all trips, trips with a noticed change, and trips driven more than 1.2 and 1.5 times the plan; share of the distance still ahead at the first notice. The destination is taken as known, which a navigation system knows only if the driver has entered it; stops on the way look like a change.
- **V3 The same in the simulated detours** of the seven types (Extensions XXI, 10 % and 20 % of the trips). The new route is taken to be known exactly at the change, so the bound is that of the trip with the correct plan. This is the best case. Same measures on the trips with a detour.
- **V4 Capacity of the Leaf.** The usable capacity of 19.7 kWh is multiplied by 0.90, 0.95, 1.05, and 1.10. SOC use, capacity input, forecasts, and everything after them are computed again for the 20 fleets of 10 cars, four starts, three seeds. The capacity itself is not a setting of the method. Reported: first certificate, certified trips, miss rate, coverage, reserve, gain and saved reserve against the constant margin.
- **V5 Missing inputs.** The seven types again with the start SOC and the temperature replaced by the training medians, as in the Leaf fleets (types without a recorded temperature: only the start SOC changes).
- **V6 Trips left out of the Audi fleets.** Counts of every step. Trips left out because of an unknown departure against the trips kept: distance, share above 20 km, hour of the end, month. The results of the 30 fleets of 30 cars are weighted to the distances of all trips (classes 0 to 5, 5 to 10, 10 to 20, 20 to 50, above 50 km). Only distance is comparable: the SOC use of the trips left out can contain standing or charging.
- **V7 Late and missing reports.** The 30 Audi fleets of 30 cars, three seeds. The network, the scores, the certificate, and the count of open trips use a trip from the time of its report on. Cases: all reports 1 h late; all 24 h late; a random 10 % of the reports 24 h late; a random 1 % and 5 % of the reports never arrive, once without a rule (the trip stays open forever) and once with the rule that a trip without a report 24 h after its departure is counted as a miss and no longer as open (no score, no learning). Seed of the draws 45. Checked: Theorem 2 in the order of the reports.
- **V8 ACI and RECAL on the OQRNN forecasts of the seven types** (scores of the new type only, the programs of the development part), for one table with all calibrators on the same trips.
- **V9 Example of a charging decision.** Fixed before looking: Tesla, seed 0, reserve 10 %; after the first certificate, the first trip with a planned distance above 20 km for which the rule asks for a charge, and the first such trip for which it lets the car leave.

### Results of Extensions XXV (30 Dec 2026)

All cases were run as written above. Two additions were made after the first look: the largest shortfall is also given for counted trips only (in the Leaf fleets, some journeys used more than one battery charge and had the full range as their bound), and for V3 the trips that leave and then end below a reserve of 10 % are counted.

- **V1.** Earned margin on the seven types: 95th percentile of the shortfall over all trips at most 0.2 pp, 99th 0.7 to 5.5 pp; over missed trips 1.6 to 14.2 and 3.5 to 23.5 pp; largest 34 pp. Fleets: largest 67 pp (Audi, a trip of 87 km with a recorded use of 100 pp).
- **V2.** 328 of 2334 trips with a noticed change. On the 182 trips driven more than 1.2 times the plan: miss rate 0.408 with the bound of the departure, 0.277 after the first, 0.057 after the last recalculation; above 5 pp 24 %, 18 %, 1 %; reserve 4.5, 6.4, 9.5 pp; 3.4 km still ahead at the first notice (median).
- **V3.** Trips with a simulated detour: miss rate 0.290 to 0.043 (10 % of the trips) and 0.217 to 0.032 (20 %). The bounds of the departure are those of Extensions XXI (difference below 1e-9).
- **V4.** Capacity 0.90 to 1.10 times 19.7 kWh: every run certified, miss rate 0.068 each time, saved reserve 21.9 to 22.4 %, gain 0.083 to 0.106. Factor 1 gives the saved test exactly.
- **V5.** Without start SOC and temperature: coverage 0.886 (0.887), miss rate 0.065 (0.064), certified trips 0.90 (0.91), reserve 3.54 pp (3.52).
- **V6.** Trips left out because of an unknown departure are longer (median 16 km against 12, 19 % above 50 km against 10 %). Weighted to the distances of all trips: miss rate 0.064 (0.064), reserve 3.78 pp (3.61).
- **V7.** On time gives the saved test exactly. Reserve 3.61 pp on time, 3.71 pp all 1 h late, 4.31 pp all 24 h late, 4.46 pp if 5 % never arrive and stay open. Counted as misses after 24 h, 5 % lost reports leave the certificate valid at 48 % of the departures, and 3 of 90 runs are never certified. No breach of Theorem 2.
- **V8.** Five held-out types: RECAL coverage 0.894, miss rate 0.059, certified 0.73, reserve 5.19 pp; ACI 0.897, 0.053, 0.80, 4.32 pp.
- **V9.** Trip 47 (charge asked for; the trip would have ended at 12 %, so it was not necessary) and trip 46 (leaves, ends at 28 %).

The paper now uses "fixed calibration level" for what was called "constant margin": the level is fixed, while the margin changes with the scores. The results are the same.

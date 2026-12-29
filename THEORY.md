# Theory: statements, proofs, and where they are used

The numbers of the theorems are those of the article and its supplement. Everything in Part 3 is additional and **not** used in the article.

| Statement | Article | Program | Tests |
|---|---|---|---|
| Theorem 1, risk certificate | Section IV-B, proof in Appendix A | `certificate.py`: `log_evidence` (equation 5), `upper_bound` (6), `monitor` | `tests/test_certificate.py`, `tests/test_certificate_details.py` |
| Certificate for the size of misses | Section IV-B, "Size of the misses" | `fleet_eval.py`: `severity` | |
| Alarm | Supplement, Section S1 | `certificate.py`: `log_alarm` | |
| Spare misses h (8) and miss level a (9) | Section IV-C | `fleet_rule.py`: `Spare`, `level`; `fleet_core.py`: `limits`, `run`; `online_margin.py`: `spare`, `depart` | `tests/test_lookahead.py`, `tests/test_events.py` |
| Theorem 2, release of reserve in a fleet | Section IV-C, proof in Appendix C | `fleet_rule.py`: `adversary`, `every_order`; `online_margin.py`: `Theorem2` | `tests/test_fleet_rule.py`, `tests/test_events.py` |
| Corollary 1, risk at departure | Section IV-B, proof in Appendix B | `smallest_margin.py`: `strict`; `departure_sim.py` | `tests/test_departure.py` |
| When an outcome is known | Sections III and V-C | `events.py`; `rwth_test.py`: `online` | `tests/test_online_order.py`, `tests/test_events.py` |
| Theorem S1, long-run coverage of each end | Section IV-A; Supplement, Section S1 | `theory_check.py` | |
| Propositions A to C, Corollary D | not in the article | `extensions.py`, `theory_check.py` | |

## Notation

| Symbol | Meaning |
|---|---|
| y_t | SOC used on trip t, in percentage points (pp) |
| β_t | upper bound on y_t, fixed at the departure |
| x_t | 1 if trip t is a miss (y_t > β_t), otherwise 0 |
| p_t | probability of a miss, given everything known before (completion order, see below) |
| S, T | misses and counted trips so far; a trip with the full range as its bound is not counted |
| p̄_T | average of p_1, ..., p_T |
| K(S, T) or K_T(τ) | evidence that p̄_T is below τ |
| U_T | proven upper limit on p̄_T |
| τ, δ | risk limit (0.10) and allowed error (0.05); certified means K_T(τ) ≥ 1/δ = 20 |
| h | spare misses |
| m, r | other trips under way at a departure; reduced trips under way |
| a | miss level of the upper bound, between a_min = 0.02 and a_max = 0.08 |

A trip is *reduced* if it leaves with a > a_min, and *cautious* otherwise.

## Two orders

- **Departure order:** a forecast is made and a bound is issued when a trip leaves. The information at this moment is the input of this trip, all earlier departures with their bounds, and the outcomes of the trips that have ended by then. The outcome of a trip that is still under way is not part of it.
- **Completion order:** the outcome of a trip becomes known, and is used for learning, calibration, and counting, when the trip ends. At equal times, arrivals come before departures.

Theorem 1 is a statement in completion order: trip t is the t-th counted trip to end. Corollary 1 is a statement in departure order. Theorem 2 follows both kinds of events one by one and needs no probability model.

# Part 1. The theorems of the article

## Theorem 1 (risk certificate)

With B = {0.05, 0.10, ..., 0.95},

  K_T(τ) = (1/19) Σ_b (1 − b)^S_T / (1 − bτ)^T,  U_T = min{τ : K_T(τ) ≥ 1/δ}, and U_T = 1 if there is no such τ.

For any forecaster, any upper bound computed from information available before each trip, and any sequence of trips, P(p̄_T ≤ U_T for all T ≥ 1) ≥ 1 − δ. So with probability at least 1 − δ, no certificate is ever valid while p̄_T ≥ τ.

**Assumptions.** The bound of a trip, and whether the trip is counted, are fixed before its outcome is known. The set B is fixed. Nothing else: trips may depend on each other, for example several trips of one car, and the risk may change.

**What it does not say.** It is a statement about the average over the finished trips of a vehicle type. It does not bound the risk of one trip, of one car, or of future trips.

**Proof.**
1. Number the counted trips in the order in which they end. The past of trip t holds the results, inputs, and bounds of all trips that ended before it, and the identity, inputs, and bound of trip t itself; these sets are nested. So p_t is the probability of a miss given that this trip ends next, not its probability at departure. For b in B, let L^b_T = Π_t (1 − b)^x_t / (1 − b p_t). Since E[(1 − b)^x_t | past] = 1 − b p_t, each L^b is a nonnegative martingale that starts at 1, and so is their average L.
2. By the inequality of arithmetic and geometric means, Π_t (1 − b p_t) ≤ (1 − b p̄_T)^T, hence K_T(p̄_T) ≤ L_T.
3. Ville's inequality: P(L_T ≥ 1/δ for some T) ≤ δ. Otherwise K_T(p̄_T) < 1/δ for all T. K_T(τ) is continuous and strictly increasing in τ, so p̄_T < U_T whenever U_T < 1. ∎

The count may also start again at a time that is chosen from past trips only, for example at the first certificate. The same proof holds for the later trips (supplement, Section S10).

## Corollary 1 (risk at departure)

Number the counted trips in the order of departure, and let p'_t be the probability of a miss on trip t given everything known at its departure and the outcomes of all trips that left earlier. With probability at least 1 − δ, the mean of p'_t over all trips that have left is at every time at most the limit U computed with every open trip counted as a miss, that is with S + m misses in T + m trips.

**Proof.** The proof of Theorem 1 holds in this order with the true number of misses of the departed trips, which is at most S + m. K decreases in the misses, so the limit computed with S + m is not smaller. ∎

The rule of the article releases reserve only if h ≥ m + 1. Then K(S + m + 1, T + m + 1) ≥ K(S + h, T + 1) ≥ 1/δ, so this stricter certificate holds at every departure with a reduced margin, the departing trip included.

## Theorem 2 (release of reserve in a fleet)

Spare misses: h = max{j ≥ 0 : K(S + j, T + 1) ≥ 1/δ}, and −1 if there is no such j. Miss level of a departing trip: a = a_min + (a_max − a_min) · min{max(h − m, 0)/4, 1}.

Suppose that h ≥ r holds at some time.
1. From then on, h ≥ r holds and the type is certified after every counted trip that ends, until a cautious trip is missed.
2. Let the next trips to end be the reduced trips under way at this time and any cautious trips. As long as at most h − r of the cautious trips are missed, the type is certified after each counted trip among them, whatever the outcomes of the reduced trips and the order of the arrivals.

**Assumptions.** None on probabilities; the statement is deterministic. h and m are those at the moment of the departure. Departures at the same time are handled one after the other, and the second one counts the first one in m.

**What it does not say.** It does not protect against misses of cautious trips. A certificate can still be lost at the end of a reduced trip if a cautious trip was missed before and used up the spare misses.

**Proof.** K(S, T) increases in T and decreases in S.

*Part 1.* Each event keeps h ≥ r, except a miss on a cautious trip.
- (a) A cautious departure changes neither h nor r.
- (b) A reduced departure needs a > a_min, so h ≥ m + 1 ≥ r + 1; afterwards r is larger by one, and h ≥ r still holds.
- (c) A trip that is not counted changes neither S nor T, and r does not grow.
- (d) A counted trip ends without a miss: h does not fall and r does not grow. Since h ≥ 0 held before, K(S, T + 1) ≥ K(S + h, T + 1) ≥ 1/δ, so the type is certified.
- (e) A counted reduced trip is missed: h ≥ r ≥ 1 held before, so K(S + 1, T + 1) ≥ K(S + h, T + 1) ≥ 1/δ. h falls by at most one and r by exactly one.

*Part 2.* After n ≥ 1 such trips there are at most r misses on reduced and h − r on cautious trips, so s ≤ h in total, and K(S + s, T + n) ≥ K(S + h, T + 1) ≥ 1/δ. ∎

With distance groups, a reduced trip needs h ≥ m + 1 in the count of the type and in that of its group, and both parts hold for each count.

# Part 2. The calibration layer (supplement, Section S1)

### Setting of the calibration layer

**The data stream.**
- A target platform produces trips t = 1, 2, …, T, numbered in the order in which they end. At most M other trips are under way at any departure.
- Each trip has a pre-trip input x_t and a true SOC drop y_t (percentage points).
- When trip t ends, the vehicle's BMS reports y_t. A bound uses only the trips that had ended at its departure.

**The base forecaster.**
- Any quantile forecaster gives a band [ℓ̂_t, û_t]. In the article this is the online quantile network OQRNN of Zhu et al., updated when a trip has ended.
- Both ℓ̂_t and û_t may depend on all data before trip t.

**Exceedance scores, one per tail.**
- Upper: e⁺_t = y_t − û_t
- Lower: e⁻_t = ℓ̂_t − y_t

**Source scores.**
- {e⁺_j, e⁻_j}, j = 1 … n_s, are out-of-fold scores of the same forecaster on the source platforms.
- Each source score gets weight m0 / n_s, so the source contributes total mass m0.
- Each of the last W target scores gets weight 1.

**The calibration quantile.**
For a level τ, Q_t(τ) is the weighted τ-quantile of the multiset

  {source scores} ∪ {the last W scores of trips that have ended} ∪ {+∞},

where the +∞ point carries the weight of the test point (1). In words: the source scores, the last W target scores, and one extra point at +∞ that stands in for the trip being predicted.

**The interval and its update.** For each tail k ∈ {+, −}, with ACI step γ > 0 and target miss rate α_k (here α_k = α/2):
- **Offset:**
  - c^k_t = Q^k_t(1 − a^k_t) if a^k_t > 0 and 1 − a^k_t < 1;
  - c^k_t = +∞ if a^k_t ≤ 0;
  - c^k_t = −∞ if a^k_t ≥ 1.
- **Interval:** C_t = [ℓ̂_t − c⁻_t, û_t + c⁺_t].
- **Miss indicators:**
  - err⁺_t = 1{y_t > û_t + c⁺_t}
  - err⁻_t = 1{y_t < ℓ̂_t − c⁻_t}
- **ACI update:** a^k_{t+1} = a^k_t + γ(α_k − err^k_t), starting from a^k_1 = α_k.

**How the code implements the ±∞ conventions.**
- If a^k_t ≤ 0, the quantile is a large constant (10³ pp). This exceeds any feasible score, because SOC drops lie in [−10, 100].
- If a^k_t ≥ 1, the offset is −10³.
- `extensions.py` counts how often either case happens (`low_level_events`).

## Theorem S1 (long-run coverage of each end)

**Assumption.** y_t lies within the limits of the interval, here −10 and 100 pp. All trips of the corrected data meet it (smallest value −4.8 pp).

For any sequence (x_t, y_t), whether shifted, drifting or even adversarial, any base forecaster, any source scores, and any m0, W ≥ 0, the following holds for each tail k and every horizon T ≥ 1:

  | (1/T) Σ_{t=1..T} err^k_t − α_k |  ≤  (max(α_k, 1 − α_k) + (M + 1) γ) / (γ T).

**Proof.** This follows the argument of Gibbs & Candès (2021, Prop. 4.1), applied to each tail separately.

*Step 1: the level a^k_t before the t-th arrival stays in [−(M+1)γ, 1 + (M+1)γ].*
- A trip that departs while the level is at most 0 has c^k = +∞, so it is not missed at this end.
- Once the level has fallen to 0 or below, only trips that departed before can lower it further. These are at most M + 1 trips, including the one that ends at the crossing, and each lowers it by at most γ. So the level does not fall below −(M+1)γ.
- A trip that departs while the level is at least 1 has c^k = −∞ and counts as a miss. In the same way, the level does not rise above 1 + (M+1)γ.
- Without overlapping trips, M = 0, and this is the known range [−γ, 1 + γ].

*Step 2: telescope.* Summing the update gives

  a^k_{T+1} − a^k_1 = γ Σ_t (α_k − err^k_t).

So | Σ_t (err^k_t − α_k) | = |a^k_{T+1} − a^k_1| / γ. Because a^k_1 = α_k and a^k_{T+1} ∈ [−(M+1)γ, 1 + (M+1)γ], the right side is at most (max(α_k, 1 − α_k) + (M+1)γ) / γ. Divide by T. ∎

The bound does not depend on the quantile function Q. Q only has to be well defined, which the weighted quantile with the +∞ test mass is. This is why the guarantee survives the platform shift that breaks split, weighted and Mondrian conformal methods.

The bound is loose for short records: without overlapping trips, α_k = 0.05, and γ = 0.01 it is 96/T, which is 0.11 after 860 trips and more than 1 below 96 trips. This theorem concerns TCQR and the other calibrators. The upper end of the earned margin does not use this update; its risk statement is Theorem 1.

# Part 3. Additional results, not in the article

Propositions A to C and Corollary D are stated for trips that do not overlap (M = 0).

These statements belong to variants that were tried during development. No number and no claim of the article depends on them.

### Proposition A. Finite-sample coverage of the mixture quantile, without ACI

This step is the weighted, non-exchangeable conformal bound of Barber, Candès, Ramdas & Tibshirani (2023, Ann. Statist., Thm 2), applied to our fixed weights.

**Setup.**
- Fix trip t and tail k, and drop ACI: use the fixed level 1 − α_k.
- Let Z_1 … Z_N be the calibration points (source and recent target), with normalised weights w̃_i = w_i / (Σ_j w_j + 1).
- Let Z_{N+1} be the test point.

**Statement.**

  P(err^k_t = 1) ≤ α_k + Σ_i w̃_i · d_TV(Z, Z^{(i)}),

where Z^{(i)} is the sequence with the test point and point i swapped. Our weights give total source mass m0/(m0 + n_t + 1) and target mass n_t/(m0 + n_t + 1), with n_t = min(t − 1, W). So the bound becomes

  P(miss) ≤ α_k + [m0/(m0 + n_t + 1)] · δ_src + [n_t/(m0 + n_t + 1)] · δ_tgt,

where δ_src is the total-variation distance between source and target score distributions (the platform shift), and δ_tgt is the drift over the last W target trips.

**What it means.**
- The cost of the platform shift decays like m0/(m0 + t). With m0 = 20, it is halved after about 20 target trips.
- The window W caps the cost of slow drift (seasons).
- Pure source calibration (n_t = 0) pays δ_src in full forever. That is exactly the failure of SCP, CQR and WCP seen on the BMW i3 and the PHEV 1.8 L.
- Pure target recalibration (m0 = 0) has no finite-sample control for small n_t. That is why RECAL under-covers in the first trips (0.78 over the first 20 trips at L1).

### Proposition B. Long-run coverage within groups

Run the construction separately within each temperature band g, with its own scores, its own ACI states and its own index of the trips in that band. Then Theorem S1 holds for each (tail, band) pair with T replaced by T_g, the number of target trips in band g:

  | (1/T_g) Σ_{t: g_t = g} err^k_t − α_k | ≤ (max(α_k, 1 − α_k) + γ) / (γ T_g).

So the long-run miss rate of each tail is controlled within every temperature band, not just on average. This is a long-run, group-conditional guarantee in the spirit of Bastani et al. (2022) and Gibbs et al. (2023), here applied online under platform shift. The cost is slower convergence, because each T_g < T.

### Proposition C. Online control of the mean reserve shortfall (variant TCQR-R)

**Setting.** At trip t the upper bound is hi_t = min(h_t + θ_t, 100), where h_t ≥ −10 is any predictable base bound (here: TCQR's fixed-level mixture quantile). The driver departs with SOC R + hi_t, so the arrival shortfall below the reserve is ℓ_t = min((y_t − hi_t)_+, B), with y_t ≤ 100. The offset is updated by θ_{t+1} = θ_t + η(ℓ_t − β), with 0 < β < B.

**Claim.** For any sequence of trips and base bounds, and every T ≥ 1,

  (1/T) Σ_{t≤T} ℓ_t ≤ β + (θ* − θ_1 + ηB)/(ηT),  with θ* = 110.

**Proof.**
1. Telescoping the update gives θ_{T+1} − θ_1 = η Σ_t (ℓ_t − β), so the average loss equals β + (θ_{T+1} − θ_1)/(ηT).
2. If θ_t ≥ θ*, then h_t + θ_t ≥ 100 ≥ y_t, so ℓ_t = 0 and θ decreases. Therefore θ can exceed θ* only by one step taken from below θ*, which is at most η(B − β) ≤ ηB. Hence θ_{T+1} ≤ θ* + ηB.
3. Substituting into step 1 gives the claim. ∎

**Remarks.**
- The guarantee is on the *magnitude* of the shortfall (pp below the reserve), not on how often it happens, and it is deterministic. With η = 1 and θ_1 = 0, the excess is at most 130/T pp: 0.27 pp after 485 trips, 0.15 pp after 861.
- It is one-sided on purpose: it bounds the unsafe direction. The realised shortfall can fall below β when the base bound is already conservative.
- This is the rolling risk-control argument of Feldman, Ringel & Romano (TMLR 2023), applied to an EV reserve loss.

### Corollary D. Risk levels per driver

Keep a separate ACI level a^k_{v,t} for each vehicle v, updated only on that vehicle's trips with that vehicle's target α_v. The calibration scores may still be pooled over the platform. Theorem S1 then applies to each vehicle's subsequence of trips: for each vehicle and tail,

  |T_v⁻¹ Σ_{t∈v} err^k_t − α_v/2| ≤ (1 − α_v/2 + γ)/(γ T_v).

Each driver's guarantee holds at their own chosen level, whatever the other drivers choose. Theorem S1 needs no exchangeability, so pooling the scores does not break it.

# References
- Ville, J. (1939). *Étude critique de la notion de collectif*.
- Waudby-Smith, I., & Ramdas, A. (2024). Estimating means of bounded random variables by betting. *J. R. Stat. Soc. B*, 86(1).
- Gibbs, I., & Candès, E. (2021). Adaptive conformal inference under distribution shift. *NeurIPS*.
- Barber, R. F., Candès, E. J., Ramdas, A., & Tibshirani, R. J. (2023). Conformal prediction beyond exchangeability. *Annals of Statistics*, 51(2).
- Bastani, O., et al. (2022). Practical adversarial multivalid conformal prediction. *NeurIPS*.
- Gibbs, I., Cherian, J., & Candès, E. (2025). Conformal prediction with conditional guarantees. *J. R. Stat. Soc. B*, 87(4).
- Feldman, S., Ringel, L., Bates, S., & Romano, Y. (2023). Achieving risk control in online learning settings. *TMLR*.

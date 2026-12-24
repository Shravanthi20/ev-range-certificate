# Theory for the tail-wise online calibration layer (TCQR)

## Notation

**The data stream.**
- A target platform produces trips t = 1, 2, …, T in time order.
- Each trip has a pre-trip input x_t and a true SOC drop y_t (percentage points).
- After trip t, the vehicle's BMS reports y_t. No other target information is used.

**The base forecaster.**
- Any quantile forecaster gives a band [ℓ̂_t, û_t]. In the paper this is the A3 network (IEEE TTE 2025), updated online by SGD, or its federated version.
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

  {source scores} ∪ {e_s : max(1, t−W) ≤ s < t} ∪ {+∞},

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

## Theorem 1 (long-run coverage per tail, with no assumptions on the data)

(Condition: y_t lies within the clipping limits of the interval. [-100, 100] pp always satisfies it; the -10 pp used in the experiments does not hold for 11 faulty development trips, see PROTOCOL.md, Extensions XI.)

For any sequence (x_t, y_t), whether shifted, drifting or even adversarial, any base forecaster, any source scores, and any m0, W ≥ 0, the following holds for each tail k and every horizon T ≥ 1:

  | (1/T) Σ_{t=1..T} err^k_t − α_k |  ≤  (max(α_k, 1 − α_k) + γ) / (γ T).

**Corollary (stranding).** Under the reserve-aware decision rule in E5, the driver departs with R + the upper bound. The long-run rate of arriving below the reserve R then converges to α/2 at rate O(1/(γT)), whatever the vehicle, driver or climate.

**Proof.** This follows the argument of Gibbs & Candès (2021, Prop. 4.1), applied to each tail separately.

*Step 1: a^k_t stays in [−γ, 1 + γ] for all t.* Use induction. Suppose a^k_t ∈ [−γ, 1 + γ].
- If a^k_t ≤ 0, then c^k_t = +∞, so err^k_t = 0 and a^k_{t+1} = a^k_t + γα_k ∈ [−γ, γ].
- If a^k_t ≥ 1, then c^k_t = −∞, so err^k_t = 1 and a^k_{t+1} = a^k_t − γ(1 − α_k) ∈ [1 − γ, 1 + γ].
- If 0 < a^k_t < 1, then a^k_{t+1} differs from a^k_t by at most γ·max(α_k, 1 − α_k) ≤ γ, so it stays in [−γ, 1 + γ].

*Step 2: telescope.* Summing the update gives

  a^k_{T+1} − a^k_1 = γ Σ_t (α_k − err^k_t).

So | Σ_t (err^k_t − α_k) | = |a^k_{T+1} − a^k_1| / γ. Because a^k_1 = α_k and a^k_{T+1} ∈ [−γ, 1 + γ], the right side is at most (max(α_k, 1 − α_k) + γ) / γ. Divide by T. ∎

The bound does not depend on the quantile function Q. Q only has to be well defined, which the weighted quantile with the +∞ test mass is. This is why the guarantee survives the platform shift that breaks split, weighted and Mondrian conformal methods.

**A finite-sample caveat to report.**
- With α_k = 0.05 and γ = 0.01, the bound is 96/T.
- That gives 0.11 for T = 861 trips (PHEV 2.0 L), but more than 1 for the BMW i3 (T = 70) and the PHEV 1.8 L (T = 87). For those, the guarantee says nothing on its own.
- That is why the mixture quantile matters in the short run (Proposition 2). Theorem 1 governs the long run, and Proposition 2 the cold start.

## Proposition 2 (finite-sample coverage of the mixture quantile, without ACI)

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

## Proposition 3 (group-conditional version)

Run the construction separately within each temperature band g, with its own scores, its own ACI states and its own index of the trips in that band. Then Theorem 1 holds for each (tail, band) pair with T replaced by T_g, the number of target trips in band g:

  | (1/T_g) Σ_{t: g_t = g} err^k_t − α_k | ≤ (max(α_k, 1 − α_k) + γ) / (γ T_g).

So the long-run miss rate of each tail is controlled within every temperature band, not just on average. This is a long-run, group-conditional guarantee in the spirit of Bastani et al. (2022) and Gibbs et al. (2023), here applied online under platform shift. The cost is slower convergence, because each T_g < T.

## Empirical check

`theory_check.py` reports, for every platform, tail and input level:
- the realised miss rate;
- the Theorem 1 bound;
- whether the realised rate lies within the bound (it must, by construction);
- `low_level_events`.

## References
- Gibbs, I., & Candès, E. (2021). Adaptive conformal inference under distribution shift. *NeurIPS*.
- Barber, R. F., Candès, E. J., Ramdas, A., & Tibshirani, R. J. (2023). Conformal prediction beyond exchangeability. *Annals of Statistics*, 51(2).
- Romano, Y., Patterson, E., & Candès, E. (2019). Conformalized quantile regression. *NeurIPS*.
- Bastani, O., et al. (2022). Practical adversarial multivalid conformal prediction. *NeurIPS*.
- Gibbs, I., Cherian, J., & Candès, E. (2023). Conformal prediction with conditional guarantees. arXiv:2305.12616.

## Theorem 4 (online control of the mean reserve shortfall; TCQR-R)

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

## Corollary 5 (per-driver risk levels)

Keep a separate ACI level a^k_{v,t} for each vehicle v, updated only on that vehicle's trips with that vehicle's target α_v. The calibration scores may still be pooled over the platform. Theorem 1 then applies to each vehicle's subsequence of trips: for each vehicle and tail,

  |T_v⁻¹ Σ_{t∈v} err^k_t − α_v/2| ≤ (1 − α_v/2 + γ)/(γ T_v).

Each driver's guarantee holds at their own chosen level, whatever the other drivers choose. Theorem 1 needs no exchangeability, so pooling the scores does not break it.

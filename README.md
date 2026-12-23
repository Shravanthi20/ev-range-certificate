# Earned reserve margins and trust certificates for EV range

Code, protocol and aggregated results for the paper *How Many Trips Until the Range Can Be Trusted? Evidence-Gated Reserve Margins with Anytime-Valid Certificates for Unseen Electric Vehicle Types*.

When a pre-trip state-of-charge (SOC) forecaster is used on an electric vehicle type it was never trained on, this code answers: **after how many trips has the range estimate been shown to be safe?**

- **Trust certificate** (`certificate.py`): after every trip, an upper limit on the average probability of arriving below the reserve. It stays valid however often it is checked.
- **Earned reserve margin** (`earned.py`): the margin starts cautious and is relaxed only when the certificate could survive a further miss.
- **SOC-Bench** (`socbench/`): the leakage-checked, leave-one-platform-out benchmark as a small package.

## Quick start (no dataset needed)
```
pip install -r requirements.txt
python demo.py
python -m pytest tests
```

## Main results (final tests, one run each, 3 seeds)

| Vehicle type | Trips | First certificate (trip) | Trips under a certificate: earned / TCQR | Over-reservation in pp: earned / TCQR |
|---|---|---|---|---|
| VW ID.3 | 1023 | 45, 45, 45 | 0.92 / 0.72 | 3.52 / 3.84 |
| CUPRA Born | 784 | 45, 45, 45 | 0.90 / 0.63 | 1.76 / 1.87 |
| Renault Zoe | 374 | 137, 121, 121 | 0.62 / 0.53 | 6.63 / 5.87 |

The smaller reserve seen on the first two types did not replicate on the Zoe, and the trip-length-aware extension showed no benefit there. The certificate is about the average over a vehicle type so far, not about each car, each trip or the future.

All aggregated tables are in `reported_results/`.

## Data
No raw data and no per-trip tables are included. Download the datasets from their owners and check their terms:

| Dataset | Source | Terms |
|---|---|---|
| VED static data | https://github.com/gsoh/VED | see repository |
| eVED | https://doi.org/10.57702/n7ce1wdh | see source |
| BMW i3 (TU Munich) | https://doi.org/10.21227/6jr9-5235 | IEEE DataPort terms |
| TUM UDS (VW ID.3, CUPRA Born) | https://github.com/TUMFTM/electric-vehicle-uds-dataset | CC BY-NC 4.0 |
| Renault Zoe | https://doi.org/10.5281/zenodo.7033914 | CC BY 4.0 |

Set `EV_DATA_ROOT` to the folder that holds `eVED/eVED_*_week.csv`, `VED-master/Data/VED_Static_Data_PHEV&EV.xlsx` and `BMWi3/Measurement Data/`. The Zoe zip uses Deflate64, which Python's `zipfile` cannot open; use 7-Zip or Windows Explorer.

## Reproducing the paper
Run from the repository root, in this order. Runs resume per platform. The full set takes several hours on a CPU.

```
# 1. Trip tables
python build_trips.py
python tum_trips.py <folder with the TUM .parquet files> results/tum_trips_raw.csv
python zoe_trips.py <folder with the two Zoe .csv files> results/zoe_trips_raw.csv

# 2. Development platforms (repeat with L0 and L2; for L0, run experiment.py without --inputs)
python experiment.py --inputs=L1
python extensions.py --inputs=L1
python analyze.py --inputs=L1
python ext_analyze.py --inputs=L1
python theory_check.py --inputs=L1
python posthoc.py --inputs=L1
python forecasters.py --inputs=L1
python upgrades.py --inputs=L1
python revision.py --inputs=L1
python xai.py --inputs=L1

# 3. Certificate and earned margin (need L0, L1 and L2 from step 2)
python certificate.py --sim
python certificate.py --real
python earned.py --dev
python earned_eval.py
python earned_sim.py

# 4. Final test 1: ID.3 and CUPRA Born
python final_test.py --inputs=L1
python final_report.py

# 5. Trip-length-aware extension (src_med.py once for TUM and for each development platform)
python tum_plan.py --inputs=L1
python src_med.py --inputs=L1 TUM
python src_med.py --inputs=L1 BMW_i3      # also Leaf_EV, PHEV_1.4L, PHEV_1.5L, PHEV_1.8L, PHEV_2.0L
python longfix.py
python longfix2.py
python longpick.py

# 6. Final test 2: Renault Zoe
python zoe_test.py --inputs=L1 --rehearse
python zoe_test.py --inputs=L1
python zoe_report.py --zoe
python zoe_extra.py

# 7. Figures
python paper/make_figures.py
python paper/make_fig9.py
```

## Protocol
`PROTOCOL.md` records the settings, every deviation, and which choices were made before or after results were seen. It is the authors' own dated log; it was not deposited in a public registry. It mentions a few files of early runs (for example `results/v1_leaky/`) that are not included here. `THEORY.md` holds the statements and proofs of the calibration layer.

`certificate_check.py`, `headroom_check.py` and `long_diag.py` are exploratory checks and not results.

## Licence
Copyright 2026 the authors of the paper. The code is released under the Apache License 2.0 (see `LICENSE`). The datasets are not part of this repository and keep their own terms.

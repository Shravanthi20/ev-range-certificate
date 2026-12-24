# Risk certificates and earned reserve margins for EV range

> **Notice, 24 December 2026: the study of the 79 cars is withdrawn.** The charging records it uses (Zenodo 10.5281/zenodo.16868546) contain altered copies: 205 pairs of files hold the same charges, shifted by whole days and with changed odometer values, partly under another battery type. The 79 cars are therefore not independent, and test drives were in the training data. All statements on the 79 cars below and in `reported_results/drives_test` and `reported_results/withdrawn_79_cars` must not be used. See the last sections of `PROTOCOL.md` and `drives_copies.py`. The seven types of the trip tests are not affected; their results with the repaired rule for overlapping trips are in `reported_results/fleet`.
> The replacement is a test on 100 separate fleets of Audi e-tron (doi:10.17632/4ptsn8pzz2.2). Its rules are fixed in `PROTOCOL.md`, Extensions XVII, before it is run (`audi_fleet_copies.py`, `audi_fleet_trips.py`, `audi_fleet_test.py`).

Code, protocol and aggregated results for the paper *Anytime-Valid Risk Certificates and Earned Reserve Margins for Range Estimation on New Electric Vehicle Types*.

When a pre-trip state-of-charge (SOC) forecaster is used on an electric vehicle type it was never trained on, this code answers: **after how many trips has the average risk of a trip using more SOC than its bound been shown to be below 10 %?** It is a statistical statement, not a safety approval.

- **Risk certificate** (`certificate.py`): after every trip, an upper limit on the average probability of arriving below the reserve. It stays valid however often it is checked.
- **Earned reserve margin** (`earned.py`): the margin starts cautious and is relaxed only when the certificate could survive a further miss.
- **Look-ahead guarantee**: with j spare misses, the certificate holds during the next j trips to end, whatever happens (`tests/test_lookahead.py`). When trips overlap, the rule used for the results below does not count the other trips under way; `fleet_rule.py` repairs this (`tests/test_fleet_rule.py`). The runs with the repaired rule are planned in `PROTOCOL.md`, Extensions XVI, and are not included yet.
- **SOC-Bench** (`socbench/`): the leakage-checked, leave-one-platform-out benchmark as a small package.

## Quick start (no dataset needed)
```
pip install -r requirements.txt
python demo.py
python -m pytest tests
```

## Main results (corrected development data, three seeds)

| Unseen type | Cars | Trips | First certificate (trip) | Certified trips: earned / constant at the same reserve | Coverage: earned / baseline | Unused reserve (pp): earned / constant 0.02 |
|---|---|---|---|---|---|---|
| VW ID.3 | 2 | 1023 | 45, 45, 45 | 0.92 / 0.54 | 0.881 / 0.777 | 3.3 / 4.7 |
| CUPRA Born | 5 | 784 | 45, 66, 45 | 0.89 / 0.69 | 0.886 / 0.747 | 1.6 / 2.2 |
| Renault Zoe | 1 | 374 | 103, 103, 120 | 0.66 / 0.46 | 0.892 / 0.908 | 6.4 / 7.7 |
| Tesla Model 3 | 1 | 1556 | 45, 121, 45 | 0.85 / 0.74 | 0.878 / 0.784 | 6.6 / 9.6 |
| Audi e-tron | 1 | 2521 | 66, 66, 66 | 0.97 / 0.71 | 0.874 / 0.673 | 2.2 / 3.4 |
| Smart electric drive | 6 | 7583 | 67, 46, 46 | 0.99 / 0.63 | 0.866 / 0.801 | 1.1 / 1.9 |
| Mitsubishi i-MiEV / Peugeot iOn | 3 | 2132 | 45, 45, 45 | 0.94 / 0.85 | 0.873 / 0.832 | 2.2 / 3.2 |
| LFP01 | 22 | 2324 drives | 170, 85, 103 | 0.92 / 0.59 | 0.873 / 0.888 | 12.9 / 17.7 |
| NMC01 | 20 | 2552 drives | 207, 196, 251 | 0.91 / 0.60 | 0.880 / 0.898 | 14.7 / 20.4 |
| NMC02 | 19 | 890 drives | 108, 152, 152 | 0.84 / 0.65 | 0.888 / 0.878 | 16.2 / 20.5 |
| NMC03 | 18 | 1758 drives | 67, 66, 46 | 0.94 / 0.49 | 0.878 / 0.888 | 15.1 / 20.6 |

The baseline is our version of the online quantile network of Zhu et al. (IEEE Trans. Transp. Electrif., 2025). A drive is everything between two charges.

**What the method does not do.** The first certificate comes at the same trip as with the constant level 0.02; TCQR and CQRmix are certified in all runs as well. On the 79 cars, 2.5 to 2.8 % of the drives use more than 5 pp above the bound, against 1.8 to 2.2 % for the baseline and 0.6 to 0.9 % for the constant level 0.02. At the same miss rate, a constant margin needs less reserve on ten of the eleven types. On the 79 cars the baseline is already close to its target and the earned margin does not raise the coverage. The calibrator CQRmix comes close in certified trips and is ahead on NMC02. With the simple margin, trips over 20 km are under-covered (0.75 to 0.81 on five types); the long-trip extension raises this to 0.88 on 690 Tesla trips, 0.86 on 940 Audi trips and 0.89 on 161 Smart trips. The certificate is about the average over a vehicle type so far, not about each car, each trip or the future.

**Corrected data.** 13 of the 2478 development trips had recording errors (a missing SOC stored as 0, or charging inside the log). `experiment.py` repairs ten and leaves out three. The first four vehicle types were first tested with the uncorrected data; these results are in `reported_results_first_run/`, and `SOC_UNCORRECTED=1` reproduces them. All results of the paper are in `reported_results/`.

## Data
No raw data and no per-trip tables are included. Download the datasets from their owners and check their terms:

| Dataset | Source | Terms |
|---|---|---|
| VED static data | https://github.com/gsoh/VED | see repository |
| eVED | https://doi.org/10.57702/n7ce1wdh | see source |
| BMW i3 (TU Munich) | https://doi.org/10.21227/6jr9-5235 | IEEE DataPort terms |
| TUM UDS (VW ID.3, CUPRA Born) | https://github.com/TUMFTM/electric-vehicle-uds-dataset | CC BY-NC 4.0 |
| Renault Zoe | https://doi.org/10.5281/zenodo.7033914 | CC BY 4.0 |
| Tesla Model 3 (TU Munich) | https://doi.org/10.14459/2026mp1845276 | CC BY-SA 4.0 |
| Audi e-tron (Stanford) | https://doi.org/10.25740/yx490wc6642 | CC BY-NC-ND 4.0: may be analysed, but converted data may not be passed on |
| Smart electric drive, i-MiEV, iOn (RWTH Aachen) | https://doi.org/10.18154/RWTH-2024-01907 | see the record page; only summary results are included here |
| Charging records of 79 cars (Tao et al.) | https://doi.org/10.5281/zenodo.16868546 | CC BY 4.0 |

Set `EV_DATA_ROOT` to the folder that holds `eVED/eVED_*_week.csv`, `VED-master/Data/VED_Static_Data_PHEV&EV.xlsx` and `BMWi3/Measurement Data/`. The Zoe zip uses Deflate64, which Python's `zipfile` cannot open; use 7-Zip or Windows Explorer.

## Reproducing the paper
After step 1 and the trip tables of steps 6 and 8, `bash run_all.sh 1 2 3 4 5 6` runs everything in `stages.txt` in the right order (about two hours on a laptop CPU). The single steps are listed below. The settings of the forecasters chosen in the first run are in `tuned_settings.json`; `SOC_RETUNE=1` tunes again.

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
python baseline_compare.py   # against the main baseline; needs all three saved test runs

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

# 7. Checks added after comments on an earlier version (margin curve, distance, cars, sensitivity,
#    BEV-only training, sudden change, overlapping trips, cost, ten seeds)
python revise_train.py --inputs=L1
python revise_eval.py                 # results/revise/*.csv
python revise_eval.py --retrained
python revise_extra.py

# 8. Third final test, Tesla Model 3 (data: doi:10.14459/2026mp1845276, CC BY-SA 4.0, not included here)
python -I tesla_trips.py "<path>/driving data" results/tesla_trips_raw.csv
python tesla_test.py --inputs=L1 --rehearse   # must reproduce the saved ID.3 forecasts
python tesla_test.py --inputs=L1
python tesla_report.py
python ext_distance.py

# 9. First run against corrected data, wider SOC range, matched risk, distance intervals, cost
python clean_run.py --inputs=L1 dev raw       # uncorrected data; must reproduce the first run
python clean_run.py --inputs=L1 test raw
python clean_run.py --inputs=L1 dev clean
python clean_run.py --inputs=L1 test clean
python review3_eval.py
python review3_tradeoff.py
python review3_ci.py
python review3_zero.py --inputs=L1
python supplement.py
python independent_check.py                  # second implementation, written from the paper text; must report 0 differences
python review3_cost.py --inputs=L1 1 Earned   # also OQRNN and TCQR; needs an idle computer

# 10. Second study: drives between charges of 79 cars (only the .xlsx tables of the data set are read)
python -I drives_data.py "<folder with the .xlsx files>" results/drives_raw.csv
python drives_test.py --inputs=L1 run --rehearse   # made-up SOC values, checks the code only
python drives_test.py --inputs=L1 run
python drives_test.py --inputs=L1 run --all        # without the plausibility rule
python drives_test.py --inputs=L1 report

# 11. Fourth final test, Audi e-tron, and two checks
python -I etron_fetch.py <data dir>                        # fetches about 1.3 of 18 GB from the owner
python -I etron_trips.py <data dir> capacity results/etron_capacity.csv
python -I etron_trips.py <data dir> sessions results/etron_sessions.csv
python -I etron_trips.py <data dir> trips results/etron_trips_raw.csv
python etron_test.py --inputs=L1 --rehearse               # made-up SOC values, checks the code only
python etron_test.py --inputs=L1
python etron_check.py                                     # second implementation, written from the formulas; must report differences below 1e-9
python fair_copy.py --inputs=L1                           # rebuilt baseline within one vehicle type
python fair_copy.py --inputs=L1 --types=Audi_e-tron
python bet_check.py                                       # fixed against adaptive bets

# 12. Fifth final test, fleet cars (Smart electric drive, i-MiEV/iOn); several cars drive at the same time
python -I rwth_trips.py <data dir> capacity results/rwth_capacity.csv
python -I rwth_trips.py <data dir> trips results/rwth_trips_raw.csv
python rwth_test.py --inputs=L1 selftest                  # on the Audi trips; must report differences of 0 (needs step 11)
python rwth_test.py --inputs=L1 run report --rehearse     # made-up SOC values, checks the code only
python rwth_test.py --inputs=L1 run report
python rwth_check.py                                      # second implementation; must report differences below 1e-9
python fair_copy.py --inputs=L1 --types=Smart_ED,iMiEV_iOn

# 13. Trips under way: how often the certificate was exposed
python exposure.py --inputs=L1

# 14. Figures of the paper (folder in FIG_OUT)
FIG_OUT=paper python paper/make_figures_ieee.py      # PowerShell: $env:FIG_OUT="paper"; python paper/make_figures_ieee.py
```

**Exact numbers.** Network training depends on the number of CPU threads. `revise_train.py` and `zoe_test.py` use two threads and reproduce the saved ID.3, Born and Zoe forecasts exactly; one or four threads give slightly different networks. Python 3.11 was used; versions are in `requirements.txt`.

## Protocol
`PROTOCOL.md` records the settings, every deviation, and which choices were made before or after results were seen. It is the authors' own dated log; it was not deposited in a public registry. It mentions a few files of early runs (for example `results/v1_leaky/`) that are not included here. `THEORY.md` holds the statements and proofs of the calibration layer.

`certificate_check.py`, `headroom_check.py` and `long_diag.py` are exploratory checks and not results.

## Licence
Copyright 2026 the authors of the paper. The code is released under the Apache License 2.0 (see `LICENSE`). The datasets are not part of this repository and keep their own terms.

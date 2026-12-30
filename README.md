# Risk certificates and earned reserve margins for EV range

Code, protocol and aggregated results for the paper *Earned Reserve Margins for Risk-Certified Electric Vehicle Range Estimation Across Vehicle Types and Fleets*.

When a pre-trip state-of-charge (SOC) forecaster is used on an electric vehicle type it was never trained on, this code answers: **after how many trips has the average risk of a trip using more SOC than its bound been shown to be below 10 %, and how much reserve may be released after that?** It is a statistical statement, not a safety approval.

- **Risk certificate** (`certificate.py`): after every trip, an upper limit on the average probability that a trip uses more SOC than its bound. It stays valid however often it is checked.
- **Earned reserve margin** (`fleet_rule.py`, `fleet_core.py`): the margin starts cautious. It is reduced only while the certificate can absorb a miss on the departing trip and on every other trip under way.
- **Fleet theorem** (proof in `fleet_rule.py`; `python fleet_rule.py` also goes through every order of 14 departures and arrivals with up to seven trips under way): the certificate then cannot be lost before a trip with the full margin is missed. An earlier version of the rule (`earned.py`) did not count the trips under way.
- **SOC-Bench** (`socbench/`): the leakage-checked, leave-one-platform-out benchmark as a small package.

## Quick start (no dataset needed)
```
git clone https://github.com/Shravanthi20/ev-range-certificate.git
cd ev-range-certificate
pip install -r requirements.txt      # Python 3.11
python -m pytest tests -v            # 91 tests, about 40 seconds
python demo.py
python online_margin.py              # the rule as an event-driven program, against the program of the paper
```
For the tests, `demo.py` and `online_margin.py`, `numpy`, `pandas`, `scipy`, `numba` and `pytest` are enough.

## Where to look

| You want | File |
|---|---|
| the method in one short program (departures and arrivals, state can be saved) | `online_margin.py` |
| the numbers of the paper | `reported_results/fleet`, `audi_fleets`, `leaf_fleets`, `after`, `robust`, `route`, `review5` |
| statements and proofs, with the sections of the paper | `THEORY.md` |
| datasets, licences, expected numbers of trips | `DATASETS.csv`, `validate_data.py` |
| what was decided when | `PROTOCOL.md` |
| results that must **not** be used | `reported_results/withdrawn_79_cars`, `reported_results/drives_test` (withdrawn study) and `reported_results_first_run` (uncorrected data) |
| older versions of the method, kept for the record | other folders of `reported_results` (`final_test`, `clean`, `revise`, `tesla_test`, `etron_test`, `rwth_test`): earlier rule or no scaling |

## Main results (three seeds)

Seven vehicle types that were not used for training (`reported_results/fleet`). The ID.3 and the CUPRA Born are **development-assisted**: after the first test, their results were used to choose the scaling for long trips. No setting was chosen with the other five types; they are the group **held out from parameter tuning** (`reported_results/robust/groups.csv`). One choice was made with their results known: the version with the scaling became the main method after both versions had been run on all seven types (`PROTOCOL.md`, Extensions XVI, F2). Without the scaling, the saved reserve on the five types is 26 % instead of 18 %, against a fixed calibration level without the scaling. In both fleet tests, everything was fixed before the run.

| Unseen type | Cars | Trips | First certificate (trip) | Certified trips: earned / fixed level at the same reserve | Coverage: earned / baseline | Unused reserve (pp): earned / fixed level 0.02 |
|---|---|---|---|---|---|---|
| VW ID.3 (development-assisted) | 2 | 1023 | 45, 45, 45 | 0.93 / 0.74 | 0.888 / 0.775 | 3.6 / 4.3 |
| CUPRA Born (development-assisted) | 5 | 784 | 45, 66, 45 | 0.90 / 0.62 | 0.891 / 0.736 | 1.6 / 2.0 |
| Renault Zoe | 1 | 374 | 103, 85, 120 | 0.73 / 0.63 | 0.903 / 0.908 | 6.3 / 7.0 |
| Tesla Model 3 | 1 | 1556 | 45, 121, 45 | 0.87 / 0.81 | 0.897 / 0.784 | 7.2 / 8.2 |
| Audi e-tron | 1 | 2521 | 45, 66, 66 | 0.97 / 0.86 | 0.887 / 0.673 | 2.5 / 3.1 |
| Smart electric drive | 6 | 7583 | 67, 46, 46 | 0.99 / 0.78 | 0.867 / 0.801 | 1.2 / 1.9 |
| Mitsubishi i-MiEV / Peugeot iOn | 3 | 2132 | 45, 45, 45 | 0.95 / 0.86 | 0.875 / 0.832 | 2.3 / 3.0 |

Mean of the five held-out types: coverage 0.886 (baseline 0.800), miss rate 0.066, certified trips 0.90, gain over a fixed calibration level with the same reserve 0.11 (95 % interval 0.06 to 0.17), reserve saved at the same share of certified trips 18 % (15 to 21).

First fleet test: 164 863 trips of 2433 Audi e-tron in 100 separate fleets (`reported_results/audi_fleets`). The plan (`PROTOCOL.md`, Extensions XVII) and the programs were in this repository before the run (commit 1b64c06).

| Fleets | First certificate (trip) | Certified trips: earned / fixed level at the same reserve | Gain (95 % interval over the fleets) | Coverage: earned / baseline | Unused reserve (pp): earned / fixed level 0.02 | Certified states at risk from trips under way: this rule / earlier rule |
|---|---|---|---|---|---|---|
| 60 fleets of 10 cars | 45 to 211 | 0.91 / 0.79 | 0.12 (0.11 to 0.13) | 0.892 / 0.725 | 3.6 / 4.3 | 0.0 / 0.1 % |
| 30 fleets of 30 cars | 45 to 227 | 0.94 / 0.81 | 0.13 (0.11 to 0.15) | 0.887 / 0.736 | 3.6 / 4.5 | 0.0 / 0.2 % |
| 10 fleets of 100 cars | 45 to 136 | 0.94 / 0.81 | 0.13 (0.11 to 0.15) | 0.890 / 0.736 | 3.9 / 4.7 | 0.0 / 2.5 % |

The gain is above zero in each of the 100 fleets. The results with the trips in which the SOC rises are in the files ending in `_rises.csv`. The baseline is our version of the online quantile network of Zhu et al. (IEEE Trans. Transp. Electrif., 2025).

Second fleet test: 157 511 trips of 205 Nissan Leaf (24 kWh) in Great Britain, every fleet started in October, January, April and July (`reported_results/leaf_fleets`). The plan (`PROTOCOL.md`, Extensions XVIII) and the programs were in this repository before the run (commit 3046aeb). The Leaf is one of the six development types, so the forecaster was trained again without it. The fleets of different size use the same cars.

| Fleets, four starts each | First certificate (trip) | Certified trips: earned / fixed level at the same reserve | Gain (95 % interval over the fleets) | Coverage: earned / baseline | Unused reserve (pp): earned / fixed level 0.02 | Certified states at risk from trips under way: this rule / earlier rule |
|---|---|---|---|---|---|---|
| 20 fleets of 10 cars (primary) | 45 to 152 | 0.96 / 0.86 | 0.10 (0.09 to 0.11) | 0.881 / 0.826 | 3.4 / 4.4 | 0.0 / 0.1 % |
| 6 fleets of 30 cars | 45 to 152 | 0.95 / 0.88 | 0.07 (0.07 to 0.08) | 0.882 / 0.827 | 3.5 / 4.4 | 0.0 / 0.4 % |
| 2 fleets of 100 cars | 45 to 183 | 0.96 / 0.89 | 0.07 | 0.883 / 0.826 | 3.6 / 4.6 | 0.0 / 7.9 % |
| 1 fleet of 205 cars | 45 to 197 | 0.99 / 0.94 | 0.05 | 0.870 / 0.836 | 3.1 / 4.3 | 0.0 / 6.4 % |

The gain is above zero in all 116 records and smaller than in the Audi fleets. Few certificates were lost with any version of the rule, so counting the trips under way prevented hardly any loss here. The results with the trips slower than 5 km/h are in the files ending in `_slow.csv`; they give the same picture (gain 0.10 in fleets of 10 cars).

**Same proof, less reserve** (`after_certificate.py`, `reported_results/after`). For the same share of certified trips, the earned margin holds 9 to 26 % less unused reserve than a fixed calibration level on the seven types (the interval of the Zoe includes zero), 19 % less in the Audi fleets of 30 cars, and 22 % less in the Nissan fleets of 10 cars. It misses more trips for this, 5 to 8 % instead of 2 to 3 %.

**After the first certificate.** On the trips that started after the first certificate, the earned margin missed 5.6 to 8.3 % on the seven types and 6.2 to 7.9 % in the fleets, below 10 % in each of the 672 runs. This analysis was made after all tests (`PROTOCOL.md`, Extensions XX).

**What the method does not do.** The first certificate comes at the same trip as with the fixed level 0.02. At the same miss rate, a fixed calibration level needs less reserve on all seven types and in the fleets. In fleets of 10 to 100 cars, the calibrator CQRmix holds 0.6 to 1.0 km (Audi) and 0.1 to 0.3 km (Nissan) less range per trip and has fewer misses, but it is certified on 0.06 to 0.15 fewer of the trips. On the Zoe, the interval of the gain over a fixed calibration level includes zero. Counting the trips under way costs 0.3 to 3.7 % more reserve in these fleets and 6.5 % in one of 1000 cars. The certificate is about the average over a vehicle type so far, not about each car, each trip or the future.

**Withdrawn study.** An earlier version contained a study of 79 cars from public charging records. The source contains altered copies: 205 pairs of files hold the same charges, shifted by whole days and with changed odometer values, partly under another battery type (`drives_copies.py`). The study is withdrawn. Its old results are kept in `reported_results/drives_test` and `reported_results/withdrawn_79_cars` for the record and must not be used.

**Outcomes are used from the arrival on** (`events.py`, `PROTOCOL.md`, Extensions XXIV). In the first version of the development runs, the network, the capacity estimate, and the calibrators learned from a trip before the next departure even if it had not ended. This concerned 37 of 2475 departures. The programs are corrected, the settings were chosen again (`dev_rerun.py`), and the development results were computed again. The order alone changes the coverage of the baseline from 0.818 to 0.817 and of TCQR by less than 0.001. With the settings chosen again on the corrected trips, the baseline covers 0.805 and TCQR 0.910. The tests on the seven types and the fleets already waited for the end of each trip and are unchanged. The rows with LightGBM and NGBoost were run again too and hardly change. The stacking rows in `lopo_macro*.csv` and the files `upgrades_L1.md` and `xai_*.csv` still come from the first version.

**Corrected data.** 13 of the 2478 development trips had recording errors (a missing SOC stored as 0, or charging inside the log). `experiment.py` repairs ten and leaves out three. The first four vehicle types were first tested with the uncorrected data; these results are in `reported_results_first_run/`, and `SOC_UNCORRECTED=1` reproduces them. The results of the paper are in `reported_results/`.

## Further checks (`reported_results/robust`)
- **Several tests at once** (`holm.csv`): gain and saved reserve stay significant on six of the seven types after the correction of Holm (not on the Zoe). More certified trips than CQRmix: significant on two types (Zoe, i-MiEV/iOn).
- **Other risk limits** (`limits.csv`): median first certificate in Audi fleets of 30 cars after 243, 85 and 29 trips for limits of 0.05, 0.10 and 0.15.
- **Errors of the planned route** (`route.csv`): the data hold driven routes; planned distance and duration are driven values with simulated errors, and **no navigation system was connected**. In ten cases with other errors, every run was certified and the average miss rate stayed at 0.063 to 0.066. On trips on which the driver leaves the route, however, 22 to 29 % are missed. The bound has to be computed again when the route changes.
- **Routes of a route planner** (`reported_results/route`): for 2335 eVED trips, the only ones with positions, the fastest route on the OpenStreetMap roads of May 2018 was computed. Driven over planned distance has a spread of 0.048 (0.05 was assumed), the duration 0.32 (0.20 was assumed), and 4 % of the trips were driven more than 1.5 times the planned distance. With these errors all 21 runs on the seven types are still certified, but the reserve rises from 3.5 to 9.0 points, and the trips with large deviations are missed often (16 to 73 %). On 57 trips with routes planned beforehand (DEVRT), no trip exceeded its bound; that is too few for a certificate.
- **Smallest certified margin** (`reported_results/margin`): a simplified form of the rule of Trakas et al. (arXiv:2610.23746) on the same forecasts. Their check that the risk has not risen since the test needs constants that are not known here and is left out. If a margin stays in use once it has passed, the certificate is valid on 0.65 of the trips of the seven types (earned margin 0.91), and in 6 of 21 runs more than 10 % of the later trips are missed. If a margin must be certified at each departure, the rule comes close (0.88, 5 % more reserve) and misses fewer trips. The same program checks the certificate at departure (Corollary 1), which counts every open trip as a miss.
- **Size of the misses** (`reported_results/review5/size.csv`): shortfall without the cap of the severity certificate, percentiles over all trips and over the missed trips.
- **New bound after a change of the route** (`route_change.py`, `route_change.csv`; `detour.csv`): on the 182 recorded trips driven more than 1.2 times the planned distance, the earned margin misses 41 % with the bound of the departure, 28 % after the first and 6 % after the last recalculation. The destination has to be known.
- **Other capacities, missing inputs, late and missing reports, trips left out** (`review5.py`; `leaf_summary.csv`, `missing.csv`, `late.csv`, `left_out*.csv`): made after the tests (`PROTOCOL.md`, Extensions XXV).
- **Repeated runs** (`repeat_check_*.txt`, `online_margin.txt`, `tests.txt`): networks trained again give the saved forecasts exactly.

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
| Audi e-tron fleet, 3082 cars (Balaram et al.) | https://doi.org/10.17632/4ptsn8pzz2.2 | CC BY-NC-ND 4.0: only summary results are included here |
| Nissan Leaf fleet, 215 cars (My Electric Avenue, EA Technology) | https://www.eatechnology.com/resources/projects/my-electric-avenue-data-download ("My Electric Avenue Technical Data") | Open Database License 1.0. The files in `reported_results/leaf_fleets` contain information from My Electric Avenue, which is made available under this licence |
| Withdrawn: charging records (Tao et al.) | https://doi.org/10.5281/zenodo.16868546 | CC BY 4.0; contains altered copies, see `drives_copies.py` |

Set `EV_DATA_ROOT` to the folder that holds `eVED/eVED_*_week.csv`, `VED-master/Data/VED_Static_Data_PHEV&EV.xlsx` and `BMWi3/Measurement Data/`. The Zoe zip uses Deflate64, which Python's `zipfile` cannot open; use 7-Zip or Windows Explorer.

## Reproducing the paper
After step 1 and the trip tables of steps 6 and 8, `bash run_all.sh 1 2 3 4 5 6` runs everything in `stages.txt` in the right order (about two hours on a laptop CPU). The single steps are listed below. The settings of the forecasters chosen in the first run are in `tuned_settings.json`; `SOC_RETUNE=1` tunes again.

```
# 1. Trip tables
python build_trips.py                       # python validate_data.py checks this table and those of the later steps
python tum_trips.py <folder with the TUM .parquet files> results/tum_trips_raw.csv
python zoe_trips.py <folder with the two Zoe .csv files> results/zoe_trips_raw.csv

# 2. Development platforms (repeat with L0 and L2; for L0, run experiment.py without --inputs)
# Forecasts are made at departures and outcomes are used from the arrival on (events.py). SOC_TRIP_ORDER=1 gives the first order, in which
# every outcome was known at the next departure: needed only to reproduce the files of the first runs (final_test, zoe_test, tesla_test).
python dev_rerun.py tune --inputs=L1        # settings of the online network from the training types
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

# 10. WITHDRAWN study of 79 cars, kept for the record; its source contains copied cars (python drives_copies.py <folder> <out.csv>)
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

# 12. Fifth final test, fleet cars (Smart electric drive, i-MiEV/iOn); several cars drive at the same time
python -I rwth_trips.py <data dir> capacity results/rwth_capacity.csv
python -I rwth_trips.py <data dir> trips results/rwth_trips_raw.csv
python rwth_test.py --inputs=L1 selftest                  # on the Audi trips; must report differences of 0 (needs step 11)
python rwth_test.py --inputs=L1 run report --rehearse     # made-up SOC values, checks the code only
python rwth_test.py --inputs=L1 run report
python rwth_check.py                                      # second implementation; must report differences below 1e-9
python fair_copy.py --inputs=L1 --types=Smart_ED,iMiEV_iOn

# 13. Results of the paper on the seven types: rule that counts the trips under way, scaling for long trips
python fleet_rule.py                                      # worst-case tests of the fleet theorem: random schedules and every order of 14 events
python fleet_forecast.py --inputs=L1                      # collects the forecasts of steps 4 to 12
python fleet_eval.py --inputs=L1                          # results/fleet/*.csv
python fleet_boot.py --inputs=L1                          # 95 % intervals, 1000 draws
python fleet_optimal.py --inputs=L1                       # best possible rule
python fleet_extra.py --inputs=L1                         # development types
python fleet_report.py --inputs=L1
python fleet_check.py                                     # second implementation; must report differences below 1e-12
python bet_check.py                                       # certificate against adaptive bets and Wald's sequential test
python final_cost.py --inputs=L1                          # time of the calibration step: this rule against its first version

# 14. Fleet test: 100 fleets of Audi e-tron (car-data.parquet from doi:10.17632/4ptsn8pzz2.2)
python -I audi_fleet_copies.py <car-data.parquet>         # search for copied cars
python -I audi_fleet_trips.py <car-data.parquet> <trips.parquet>
python audi_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report --rehearse     # made-up SOC values
python audi_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report                # about 11 minutes, 8 processes
python audi_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report --with-rises
python fleet_check.py 30-01,30-02 results/audi_fleets fleet                                   # second implementation

# 15. Second fleet test: 24 kWh Nissan Leaf, each fleet started in four seasons
python -I leaf_fleet_copies.py <folder>/EVTripData.csv    # search for copied cars
python -I leaf_fleet_trips.py <folder> <trips.parquet>
python leaf_fleet_test.py --inputs=L1 prepare             # forecaster tuned without any Leaf
python leaf_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report --rehearse     # made-up energy values
python leaf_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report                # 8 processes
python leaf_fleet_test.py --inputs=L1 --fleet-trips=<trips.parquet> run report --with-slow
python fleet_check.py 10-01_2014-10,10-02_2014-10 results/leaf_fleets fleet                   # second implementation

python after_certificate.py --inputs=L1                    # reserve at equal proof, trips after the first certificate (needs steps 13 to 15)
python robust.py --inputs=L1                               # five held-out types, corrected p-values, risk limits 0.05, 0.10, 0.15
python route_errors.py --inputs=L1                         # larger and one-sided errors of the planned route; its case "main" trains again and must reproduce the forecasts
python route_gps.py                                        # positions of the eVED trips
python route_plan.py                                       # fastest route of each trip (road map: see DATASETS.csv, path in ROAD_MAP)
python route_planner_test.py --inputs=L1 errors            # then: dev, seven
python route_change.py --inputs=L1 points                  # remaining route after every 500 m; then: test
python review5.py --inputs=L1 size                         # also: example, local, detour, missing
python review5.py --inputs=L1 --fleet-trips=<trips of step 14> late       # also: left (about 15 minutes, 8 processes)
python review5.py --inputs=L1 --fleet-trips=<trips of step 15> leaf       # other capacities of the Leaf
python devrt_test.py --inputs=L1                           # 57 trips with routes planned beforehand
python smallest_margin.py --inputs=L1                      # smallest certified margin, certificate at departure
python departure_sim.py                                    # simulated fleets in which missed trips last longer
python repeat_check.py --inputs=L1 dev                     # trains the development types again and compares with the saved forecasts (also: audi, leaf)
python online_margin.py                                    # event-driven program against the bounds of the paper; must report differences of 0

# 16. Figures of the paper (folder in FIG_OUT)
FIG_OUT=paper python paper/make_figures_ieee.py      # PowerShell: $env:FIG_OUT="paper"; python paper/make_figures_ieee.py
FIG_OUT=paper python paper/make_figures_fleet.py --inputs=L1
FIG_OUT=paper RESULTS=reported_results python paper/make_figures_results.py      # four figures from the saved tables; needs no data
```

**Exact numbers.** Network training depends on the number of CPU threads. `revise_train.py` and `zoe_test.py` use two threads and reproduce the saved ID.3, Born and Zoe forecasts exactly; one or four threads give slightly different networks. Python 3.11.3 was used on Windows 11; versions are in `requirements.txt`. The folds of the training scores are written out in `folds.py`, because older versions of scikit-learn split groups of the same size in another way. With them, scikit-learn 1.4.2 and 1.9.1 give the same training scores. LightGBM, NGBoost, CatBoost and InterpretML are needed for the development comparisons only.

## Protocol
`PROTOCOL.md` records the settings, every deviation, and which choices were made before or after results were seen. It is the authors' own dated log; it was not deposited in a public registry. The plans of the two fleet tests were in this repository before the runs (commits 1b64c06 and 3046aeb). It mentions a few files of early runs (for example `results/v1_leaky/`) that are not included here. `THEORY.md` holds the two theorems of the paper, the theorem of the supplement, and, marked as such, additional statements that the paper does not use.

`certificate_check.py`, `headroom_check.py` and `long_diag.py` are exploratory checks and not results.

## Licence
Copyright 2026 the authors of the paper. The code is released under the Apache License 2.0 (see `LICENSE`). The datasets are not part of this repository and keep their own terms.

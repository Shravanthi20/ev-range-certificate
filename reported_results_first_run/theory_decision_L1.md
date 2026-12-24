


### Theorem 1 check, inputs L1 (seed 0). Bound = (0.95 + 0.01)/(0.01 T)
| method     | platform   |   T |   upper_miss |   lower_miss |   bound | upper_ok   | lower_ok   |   max_group_excess_over_bound |
|:-----------|:-----------|----:|-------------:|-------------:|--------:|:-----------|:-----------|------------------------------:|
| B3+TCQR    | BMW_i3     |  70 |        0.057 |        0.043 |   1.371 | True       | True       |                           nan |
| B3+TCQR    | Leaf_EV    | 485 |        0.049 |        0.049 |   0.198 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.4L  | 791 |        0.048 |        0.043 |   0.121 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.5L  | 184 |        0.038 |        0.033 |   0.522 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.8L  |  87 |        0.023 |        0.057 |   1.103 | True       | True       |                           nan |
| B3+TCQR    | PHEV_2.0L  | 861 |        0.051 |        0.052 |   0.111 | True       | True       |                           nan |
| FL-B3+TCQR | BMW_i3     |  70 |        0.043 |        0.043 |   1.371 | True       | True       |                           nan |
| FL-B3+TCQR | Leaf_EV    | 485 |        0.052 |        0.045 |   0.198 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.4L  | 791 |        0.048 |        0.044 |   0.121 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.5L  | 184 |        0.043 |        0.033 |   0.522 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.8L  |  87 |        0.023 |        0.057 |   1.103 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_2.0L  | 861 |        0.051 |        0.053 |   0.111 | True       | True       |                           nan |
| B3+TCQR-G  | BMW_i3     |  70 |        0.043 |        0.014 |   1.371 | True       | True       |                             0 |
| B3+TCQR-G  | Leaf_EV    | 485 |        0.043 |        0.037 |   0.198 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.4L  | 791 |        0.048 |        0.04  |   0.121 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.5L  | 184 |        0.038 |        0.033 |   0.522 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.8L  |  87 |        0.034 |        0.057 |   1.103 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_2.0L  | 861 |        0.051 |        0.05  |   0.111 | True       | True       |                             0 |

low_level_events per platform: {'BMW_i3': 0, 'Leaf_EV': 0, 'PHEV_1.4L': 0, 'PHEV_1.5L': 0, 'PHEV_1.8L': 0, 'PHEV_2.0L': 0}

### E5 reserve-aware decision metrics, inputs L1 (macro over platforms; seed-0 curves)
|                     |   violation (arr<R) |   severe (arr<R-5pp) |   mean shortfall pp |   mean over-reservation pp |   declared-safe trips (start SOC view) |   of which ended < 10% |
|:--------------------|--------------------:|---------------------:|--------------------:|---------------------------:|---------------------------------------:|-----------------------:|
| SCP                 |              0.1533 |               0.0273 |              0.5042 |                   nan      |                                    nan |                    nan |
| CQR                 |              0.1597 |               0.0451 |              0.6934 |                   nan      |                                    nan |                    nan |
| ACI                 |              0.0883 |               0.0184 |              0.3221 |                   nan      |                                    nan |                    nan |
| RECAL               |              0.074  |               0.0159 |              0.2622 |                   nan      |                                    nan |                    nan |
| B1_stacking_A1feats |              0.1726 |               0.0962 |              1.1779 |                   nan      |                                    nan |                    nan |
| PROP                |              0.0716 |               0.0089 |              0.2003 |                   nan      |                                    nan |                    nan |
| B3_online_QRNN      |              0.112  |               0.0218 |              0.3906 |                     5.0668 |                                   2293 |                      6 |
| B3+PROPcal_noCorr   |              0.0583 |               0.0057 |              0.1544 |                     8.9638 |                                   2207 |                      6 |
| B3+TCQR             |              0.0445 |               0.0036 |              0.1434 |                     7.907  |                                   2258 |                      4 |
| B3+TCQR-G           |              0.043  |               0.0055 |              0.1444 |                     9.1233 |                                   2249 |                      3 |
| FL-B3               |              0.0849 |               0.0109 |              0.2634 |                     5.6272 |                                   2295 |                      7 |
| FL-B3+TCQR          |              0.0433 |               0.0036 |              0.1458 |                     8.0768 |                                   2261 |                      3 |
| FL-B3+TCQR-G        |              0.0422 |               0.0038 |              0.1334 |                    10.7788 |                                   2240 |                      4 |
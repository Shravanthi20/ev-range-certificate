


### Theorem 1 check, inputs L1 (seed 0). Bound = (0.95 + 0.01)/(0.01 T)
| method     | platform   |   T |   upper_miss |   lower_miss |   bound | upper_ok   | lower_ok   |   max_group_excess_over_bound |
|:-----------|:-----------|----:|-------------:|-------------:|--------:|:-----------|:-----------|------------------------------:|
| B3+TCQR    | BMW_i3     |  68 |        0.059 |        0.029 |   1.412 | True       | True       |                           nan |
| B3+TCQR    | Leaf_EV    | 485 |        0.049 |        0.049 |   0.198 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.4L  | 791 |        0.047 |        0.047 |   0.121 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.5L  | 184 |        0.049 |        0.043 |   0.522 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.8L  |  87 |        0.023 |        0.069 |   1.103 | True       | True       |                           nan |
| B3+TCQR    | PHEV_2.0L  | 860 |        0.052 |        0.052 |   0.112 | True       | True       |                           nan |
| FL-B3+TCQR | BMW_i3     |  68 |        0.059 |        0.029 |   1.412 | True       | True       |                           nan |
| FL-B3+TCQR | Leaf_EV    | 485 |        0.049 |        0.047 |   0.198 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.4L  | 791 |        0.049 |        0.048 |   0.121 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.5L  | 184 |        0.049 |        0.043 |   0.522 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.8L  |  87 |        0.023 |        0.069 |   1.103 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_2.0L  | 860 |        0.05  |        0.05  |   0.112 | True       | True       |                           nan |
| B3+TCQR-G  | BMW_i3     |  68 |        0.044 |        0.015 |   1.412 | True       | True       |                             0 |
| B3+TCQR-G  | Leaf_EV    | 485 |        0.045 |        0.039 |   0.198 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.4L  | 791 |        0.044 |        0.044 |   0.121 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.5L  | 184 |        0.049 |        0.027 |   0.522 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.8L  |  87 |        0.046 |        0.08  |   1.103 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_2.0L  | 860 |        0.05  |        0.049 |   0.112 | True       | True       |                             0 |

low_level_events per platform: {'BMW_i3': 0, 'Leaf_EV': 0, 'PHEV_1.4L': 0, 'PHEV_1.5L': 0, 'PHEV_1.8L': 0, 'PHEV_2.0L': 0}

### E5 reserve-aware decision metrics, inputs L1 (macro over platforms; seed-0 curves)
|                     |   violation (arr<R) |   severe (arr<R-5pp) |   mean shortfall pp |   mean over-reservation pp |   declared-safe trips (start SOC view) |   of which ended < 10% |
|:--------------------|--------------------:|---------------------:|--------------------:|---------------------------:|---------------------------------------:|-----------------------:|
| SCP                 |              0.1164 |               0.0168 |              0.2637 |                   nan      |                                    nan |                    nan |
| CQR                 |              0.1534 |               0.0401 |              0.5574 |                   nan      |                                    nan |                    nan |
| ACI                 |              0.0867 |               0.0122 |              0.1757 |                   nan      |                                    nan |                    nan |
| RECAL               |              0.0688 |               0.0112 |              0.1645 |                   nan      |                                    nan |                    nan |
| B1_stacking_A1feats |              0.1625 |               0.0936 |              1.133  |                   nan      |                                    nan |                    nan |
| PROP                |              0.0613 |               0.0046 |              0.0959 |                   nan      |                                    nan |                    nan |
| B3_online_QRNN      |              0.1165 |               0.0173 |              0.2645 |                     4.9424 |                                   2293 |                      3 |
| B3+PROPcal_noCorr   |              0.059  |               0.0031 |              0.0869 |                     7.5692 |                                   2255 |                      4 |
| B3+TCQR             |              0.0466 |               0.0008 |              0.0752 |                     7.5047 |                                   2258 |                      2 |
| B3+TCQR-G           |              0.0464 |               0.0048 |              0.0869 |                     8.2593 |                                   2252 |                      1 |
| FL-B3               |              0.0949 |               0.0098 |              0.1989 |                     5.2491 |                                   2297 |                      6 |
| FL-B3+TCQR          |              0.0466 |               0.0014 |              0.0778 |                     7.6473 |                                   2261 |                      2 |
| FL-B3+TCQR-G        |              0.045  |               0.0014 |              0.0766 |                     8.7089 |                                   2250 |                      3 |
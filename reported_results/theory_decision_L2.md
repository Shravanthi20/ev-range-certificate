


### Theorem 1 check, inputs L2 (seed 0). Bound = (0.95 + 0.01)/(0.01 T)
| method     | platform   |   T |   upper_miss |   lower_miss |   bound | upper_ok   | lower_ok   |   max_group_excess_over_bound |
|:-----------|:-----------|----:|-------------:|-------------:|--------:|:-----------|:-----------|------------------------------:|
| B3+TCQR    | BMW_i3     |  70 |        0.071 |        0.043 |   1.371 | True       | True       |                           nan |
| B3+TCQR    | Leaf_EV    | 485 |        0.052 |        0.049 |   0.198 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.4L  | 791 |        0.048 |        0.044 |   0.121 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.5L  | 184 |        0.043 |        0.043 |   0.522 | True       | True       |                           nan |
| B3+TCQR    | PHEV_1.8L  |  87 |        0.023 |        0.057 |   1.103 | True       | True       |                           nan |
| B3+TCQR    | PHEV_2.0L  | 861 |        0.052 |        0.05  |   0.111 | True       | True       |                           nan |
| FL-B3+TCQR | BMW_i3     |  70 |        0.057 |        0.043 |   1.371 | True       | True       |                           nan |
| FL-B3+TCQR | Leaf_EV    | 485 |        0.049 |        0.049 |   0.198 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.4L  | 791 |        0.051 |        0.046 |   0.121 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.5L  | 184 |        0.049 |        0.049 |   0.522 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_1.8L  |  87 |        0.023 |        0.069 |   1.103 | True       | True       |                           nan |
| FL-B3+TCQR | PHEV_2.0L  | 861 |        0.05  |        0.053 |   0.111 | True       | True       |                           nan |
| B3+TCQR-G  | BMW_i3     |  70 |        0.043 |        0.014 |   1.371 | True       | True       |                             0 |
| B3+TCQR-G  | Leaf_EV    | 485 |        0.045 |        0.043 |   0.198 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.4L  | 791 |        0.043 |        0.04  |   0.121 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.5L  | 184 |        0.043 |        0.027 |   0.522 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_1.8L  |  87 |        0.034 |        0.057 |   1.103 | True       | True       |                             0 |
| B3+TCQR-G  | PHEV_2.0L  | 861 |        0.05  |        0.048 |   0.111 | True       | True       |                             0 |

low_level_events per platform: {'BMW_i3': 0, 'Leaf_EV': 0, 'PHEV_1.4L': 0, 'PHEV_1.5L': 0, 'PHEV_1.8L': 0, 'PHEV_2.0L': 0}

### E5 reserve-aware decision metrics, inputs L2 (macro over platforms; seed-0 curves)
|                     |   violation (arr<R) |   severe (arr<R-5pp) |   mean shortfall pp |   mean over-reservation pp |   declared-safe trips (start SOC view) |   of which ended < 10% |
|:--------------------|--------------------:|---------------------:|--------------------:|---------------------------:|---------------------------------------:|-----------------------:|
| SCP                 |              0.1908 |               0.0415 |              0.7389 |                   nan      |                                    nan |                    nan |
| CQR                 |              0.1347 |               0.038  |              0.5719 |                   nan      |                                    nan |                    nan |
| ACI                 |              0.1028 |               0.0246 |              0.38   |                   nan      |                                    nan |                    nan |
| RECAL               |              0.0674 |               0.0155 |              0.2422 |                   nan      |                                    nan |                    nan |
| B1_stacking_A1feats |              0.1658 |               0.0826 |              1.0824 |                   nan      |                                    nan |                    nan |
| PROP                |              0.0786 |               0.0124 |              0.2047 |                   nan      |                                    nan |                    nan |
| B3_online_QRNN      |              0.1054 |               0.0195 |              0.368  |                     5.8172 |                                   2293 |                      7 |
| B3+PROPcal_noCorr   |              0.0701 |               0.0068 |              0.1694 |                     9.1995 |                                   2223 |                      6 |
| B3+TCQR             |              0.0483 |               0.0068 |              0.1552 |                     8.5028 |                                   2252 |                      5 |
| B3+TCQR-G           |              0.0432 |               0.0066 |              0.1612 |                     9.7777 |                                   2244 |                      4 |
| FL-B3               |              0.0953 |               0.0164 |              0.2952 |                     6.4929 |                                   2282 |                      8 |
| FL-B3+TCQR          |              0.0465 |               0.0047 |              0.1524 |                     8.9673 |                                   2252 |                      5 |
| FL-B3+TCQR-G        |              0.0394 |               0.0045 |              0.1529 |                    10.5513 |                                   2244 |                      6 |
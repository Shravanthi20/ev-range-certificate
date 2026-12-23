### E12 online shortfall risk control, inputs L1 (macro over platforms, 3 seeds)
| method             |   shortfall |   violation |   severe |    over |    cover |   winkler |
|:-------------------|------------:|------------:|---------:|--------:|---------:|----------:|
| A3 raw band        |      0.3623 |      0.1005 |   0.0215 |  5.4161 | nan      |  nan      |
| TCQR-R (beta=0.05) |      0.1156 |      0.0379 |   0.0031 | 10.3029 |   0.9143 |   24.0256 |
| TCQR-R (beta=0.1)  |      0.1558 |      0.0674 |   0.0034 |  9.2719 |   0.8848 |   23.7583 |
| TCQR-R (beta=0.2)  |      0.2453 |      0.12   |   0.0073 |  8.0007 |   0.8322 |   24.1893 |
| TCQR (alpha=0.10)  |      0.1369 |      0.0448 |   0.0038 |  8.2035 |   0.9074 |  nan      |

Realised mean shortfall per platform (pp; target = beta)
| method             |   BMW_i3 |   Leaf_EV |   PHEV_1.4L |   PHEV_1.5L |   PHEV_1.8L |   PHEV_2.0L |
|:-------------------|---------:|----------:|------------:|------------:|------------:|------------:|
| TCQR-R (beta=0.05) |    0.452 |     0.05  |       0.051 |       0.048 |       0.036 |       0.056 |
| TCQR-R (beta=0.1)  |    0.485 |     0.099 |       0.099 |       0.094 |       0.054 |       0.104 |
| TCQR-R (beta=0.2)  |    0.549 |     0.197 |       0.198 |       0.192 |       0.135 |       0.202 |

At matched mean over-reservation (TCQR's alpha swept 0.02-0.30, interpolated; NaN = outside TCQR's range)
|   beta |   over-reservation (pp) |   TCQR-R shortfall |   TCQR shortfall at same over |   TCQR-R severe |   TCQR severe at same over |   TCQR-R violation |   TCQR violation at same over |
|-------:|------------------------:|-------------------:|------------------------------:|----------------:|---------------------------:|-------------------:|------------------------------:|
|   0.05 |                 10.3029 |             0.1156 |                        0.1198 |          0.0031 |                     0.0034 |             0.0379 |                        0.0395 |
|   0.1  |                  9.2719 |             0.1558 |                        0.1282 |          0.0034 |                     0.0036 |             0.0674 |                        0.0421 |
|   0.2  |                  8.0007 |             0.2453 |                        0.1442 |          0.0073 |                     0.0042 |             0.12   |                        0.0487 |

Risk-control bound holds in 54/54 platform x seed x beta runs; bound < 0.5 pp (informative) in 45.

### E13 per-driver risk levels, inputs L1 (pooled over vehicles in each profile, 3 seeds)
| profile   |   vehicles |   trips |   target upper miss |   upper_miss |   violation |   unnecessary |
|:----------|-----------:|--------:|--------------------:|-------------:|------------:|--------------:|
| cautious  |          9 |     726 |                0.02 |       0.0161 |      0.0005 |        0.2678 |
| relaxed   |          9 |    1051 |                0.1  |       0.0939 |      0.0053 |        0.1366 |
| standard  |          9 |     701 |                0.05 |       0.0428 |      0.0013 |        0.1877 |

Per-vehicle Theorem 1 check: holds for 81/81 vehicle x seed streams. Vehicles with >= 100 trips: 10, mean |upper miss - alpha/2| = 0.012 (max 0.046).

| vehicle   | profile   |   alpha |   T |   upper_miss |   abs_err |
|:----------|:----------|--------:|----:|-------------:|----------:|
| VED_569   | cautious  |    0.04 | 161 |        0.01  |     0.01  |
| VED_457   | cautious  |    0.04 | 182 |        0.024 |     0.004 |
| VED_10    | cautious  |    0.04 | 189 |        0.019 |     0.001 |
| VED_550   | relaxed   |    0.2  | 277 |        0.085 |     0.015 |
| VED_455   | relaxed   |    0.2  | 286 |        0.087 |     0.013 |
| VED_371   | relaxed   |    0.2  | 288 |        0.111 |     0.011 |
| VED_388   | standard  |    0.1  | 116 |        0.072 |     0.022 |
| VED_11    | standard  |    0.1  | 126 |        0.048 |     0.002 |
| VED_561   | standard  |    0.1  | 163 |        0.004 |     0.046 |
| VED_537   | standard  |    0.1  | 182 |        0.048 |     0.002 |
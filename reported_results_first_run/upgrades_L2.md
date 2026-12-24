### E12 online shortfall risk control, inputs L2 (macro over platforms, 3 seeds)
| method             |   shortfall |   violation |   severe |    over |    cover |   winkler |
|:-------------------|------------:|------------:|---------:|--------:|---------:|----------:|
| A3 raw band        |      0.3587 |      0.0976 |   0.0228 |  6.2017 | nan      |  nan      |
| TCQR-R (beta=0.05) |      0.1324 |      0.0293 |   0.0053 | 11.971  |   0.9239 |   26.3927 |
| TCQR-R (beta=0.1)  |      0.1692 |      0.0495 |   0.0067 | 10.6646 |   0.9037 |   25.7865 |
| TCQR-R (beta=0.2)  |      0.2555 |      0.0944 |   0.0105 |  9.074  |   0.8588 |   25.8359 |
| TCQR (alpha=0.10)  |      0.1629 |      0.046  |   0.006  |  8.7677 |   0.9072 |  nan      |

Realised mean shortfall per platform (pp; target = beta)
| method             |   BMW_i3 |   Leaf_EV |   PHEV_1.4L |   PHEV_1.5L |   PHEV_1.8L |   PHEV_2.0L |
|:-------------------|---------:|----------:|------------:|------------:|------------:|------------:|
| TCQR-R (beta=0.05) |    0.519 |     0.051 |       0.051 |       0.062 |       0.059 |       0.053 |
| TCQR-R (beta=0.1)  |    0.551 |     0.1   |       0.1   |       0.095 |       0.067 |       0.102 |
| TCQR-R (beta=0.2)  |    0.616 |     0.198 |       0.199 |       0.19  |       0.13  |       0.2   |

At matched mean over-reservation (TCQR's alpha swept 0.02-0.30, interpolated; NaN = outside TCQR's range)
|   beta |   over-reservation (pp) |   TCQR-R shortfall |   TCQR shortfall at same over |   TCQR-R severe |   TCQR severe at same over |   TCQR-R violation |   TCQR violation at same over |
|-------:|------------------------:|-------------------:|------------------------------:|----------------:|---------------------------:|-------------------:|------------------------------:|
|   0.05 |                 11.971  |             0.1324 |                        0.1424 |          0.0053 |                     0.0052 |             0.0293 |                        0.0375 |
|   0.1  |                 10.6646 |             0.1692 |                        0.1508 |          0.0067 |                     0.0055 |             0.0495 |                        0.0409 |
|   0.2  |                  9.074  |             0.2555 |                        0.1609 |          0.0105 |                     0.0059 |             0.0944 |                        0.0452 |

Risk-control bound holds in 54/54 platform x seed x beta runs; bound < 0.5 pp (informative) in 45.

### E13 per-driver risk levels, inputs L2 (pooled over vehicles in each profile, 3 seeds)
| profile   |   vehicles |   trips |   target upper miss |   upper_miss |   violation |   unnecessary |
|:----------|-----------:|--------:|--------------------:|-------------:|------------:|--------------:|
| cautious  |          9 |     726 |                0.02 |       0.0179 |      0.0003 |        0.305  |
| relaxed   |          9 |    1051 |                0.1  |       0.0958 |      0.0063 |        0.1533 |
| standard  |          9 |     701 |                0.05 |       0.0433 |      0.0014 |        0.2042 |

Per-vehicle Theorem 1 check: holds for 81/81 vehicle x seed streams. Vehicles with >= 100 trips: 10, mean |upper miss - alpha/2| = 0.011 (max 0.034).

| vehicle   | profile   |   alpha |   T |   upper_miss |   abs_err |
|:----------|:----------|--------:|----:|-------------:|----------:|
| VED_569   | cautious  |    0.04 | 161 |        0.014 |     0.006 |
| VED_457   | cautious  |    0.04 | 182 |        0.027 |     0.007 |
| VED_10    | cautious  |    0.04 | 189 |        0.023 |     0.003 |
| VED_550   | relaxed   |    0.2  | 277 |        0.091 |     0.009 |
| VED_455   | relaxed   |    0.2  | 286 |        0.092 |     0.008 |
| VED_371   | relaxed   |    0.2  | 288 |        0.108 |     0.008 |
| VED_388   | standard  |    0.1  | 116 |        0.075 |     0.025 |
| VED_11    | standard  |    0.1  | 126 |        0.04  |     0.01  |
| VED_561   | standard  |    0.1  | 163 |        0.016 |     0.034 |
| VED_537   | standard  |    0.1  | 182 |        0.048 |     0.002 |
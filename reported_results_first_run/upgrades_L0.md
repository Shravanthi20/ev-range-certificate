### E12 online shortfall risk control, inputs L0 (macro over platforms, 3 seeds)
| method             |   shortfall |   violation |   severe |    over |    cover |   winkler |
|:-------------------|------------:|------------:|---------:|--------:|---------:|----------:|
| A3 raw band        |      0.4707 |      0.1124 |   0.0299 |  5.136  | nan      |  nan      |
| TCQR-R (beta=0.05) |      0.1204 |      0.0381 |   0.0073 | 10.9862 |   0.9147 |   24.8584 |
| TCQR-R (beta=0.1)  |      0.158  |      0.0674 |   0.008  |  9.8581 |   0.8854 |   24.445  |
| TCQR-R (beta=0.2)  |      0.2352 |      0.1165 |   0.0092 |  8.3258 |   0.8366 |   24.3786 |
| TCQR (alpha=0.10)  |      0.1469 |      0.0412 |   0.008  |  8.2396 |   0.9116 |  nan      |

Realised mean shortfall per platform (pp; target = beta)
| method             |   BMW_i3 |   Leaf_EV |   PHEV_1.4L |   PHEV_1.5L |   PHEV_1.8L |   PHEV_2.0L |
|:-------------------|---------:|----------:|------------:|------------:|------------:|------------:|
| TCQR-R (beta=0.05) |    0.448 |     0.05  |       0.049 |       0.047 |       0.072 |       0.057 |
| TCQR-R (beta=0.1)  |    0.48  |     0.099 |       0.098 |       0.093 |       0.072 |       0.106 |
| TCQR-R (beta=0.2)  |    0.544 |     0.197 |       0.197 |       0.191 |       0.078 |       0.204 |

At matched mean over-reservation (TCQR's alpha swept 0.02-0.30, interpolated; NaN = outside TCQR's range)
|   beta |   over-reservation (pp) |   TCQR-R shortfall |   TCQR shortfall at same over |   TCQR-R severe |   TCQR severe at same over |   TCQR-R violation |   TCQR violation at same over |
|-------:|------------------------:|-------------------:|------------------------------:|----------------:|---------------------------:|-------------------:|------------------------------:|
|   0.05 |                 10.9862 |             0.1204 |                        0.1273 |          0.0073 |                     0.0069 |             0.0381 |                        0.033  |
|   0.1  |                  9.8581 |             0.158  |                        0.1353 |          0.008  |                     0.0074 |             0.0674 |                        0.0364 |
|   0.2  |                  8.3258 |             0.2352 |                        0.1463 |          0.0092 |                     0.008  |             0.1165 |                        0.041  |

Risk-control bound holds in 54/54 platform x seed x beta runs; bound < 0.5 pp (informative) in 45.

### E13 per-driver risk levels, inputs L0 (pooled over vehicles in each profile, 3 seeds)
| profile   |   vehicles |   trips |   target upper miss |   upper_miss |   violation |   unnecessary |
|:----------|-----------:|--------:|--------------------:|-------------:|------------:|--------------:|
| cautious  |          9 |     726 |                0.02 |       0.0174 |      0.0003 |        0.2447 |
| relaxed   |          9 |    1051 |                0.1  |       0.0888 |      0.0052 |        0.1358 |
| standard  |          9 |     701 |                0.05 |       0.0428 |      0.0017 |        0.1826 |

Per-vehicle Theorem 1 check: holds for 81/81 vehicle x seed streams. Vehicles with >= 100 trips: 10, mean |upper miss - alpha/2| = 0.012 (max 0.050).

| vehicle   | profile   |   alpha |   T |   upper_miss |   abs_err |
|:----------|:----------|--------:|----:|-------------:|----------:|
| VED_569   | cautious  |    0.04 | 161 |        0.012 |     0.008 |
| VED_457   | cautious  |    0.04 | 182 |        0.022 |     0.002 |
| VED_10    | cautious  |    0.04 | 189 |        0.025 |     0.005 |
| VED_550   | relaxed   |    0.2  | 277 |        0.09  |     0.01  |
| VED_455   | relaxed   |    0.2  | 286 |        0.089 |     0.011 |
| VED_371   | relaxed   |    0.2  | 288 |        0.101 |     0.001 |
| VED_388   | standard  |    0.1  | 116 |        0.075 |     0.025 |
| VED_11    | standard  |    0.1  | 126 |        0.042 |     0.008 |
| VED_561   | standard  |    0.1  | 163 |        0     |     0.05  |
| VED_537   | standard  |    0.1  | 182 |        0.048 |     0.002 |
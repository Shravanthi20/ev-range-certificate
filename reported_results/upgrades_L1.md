### E12 online shortfall risk control, inputs L1 (macro over platforms, 3 seeds)
| method             |   shortfall |   violation |   severe |   over |    cover |   winkler |
|:-------------------|------------:|------------:|---------:|-------:|---------:|----------:|
| A3 raw band        |      0.2897 |      0.1001 |   0.0215 | 5.0335 | nan      |  nan      |
| TCQR-R (beta=0.05) |      0.0525 |      0.0353 |   0.0007 | 8.9498 |   0.9175 |   17.1632 |
| TCQR-R (beta=0.1)  |      0.0931 |      0.0627 |   0.0015 | 7.8218 |   0.8901 |   16.8066 |
| TCQR-R (beta=0.2)  |      0.1841 |      0.1175 |   0.0055 | 6.5213 |   0.8353 |   17.2351 |
| TCQR (alpha=0.10)  |      0.0699 |      0.0441 |   0.0012 | 7.7477 |   0.9087 |  nan      |

Realised mean shortfall per platform (pp; target = beta)
| method             |   BMW_i3 |   Leaf_EV |   PHEV_1.4L |   PHEV_1.5L |   PHEV_1.8L |   PHEV_2.0L |
|:-------------------|---------:|----------:|------------:|------------:|------------:|------------:|
| TCQR-R (beta=0.05) |    0.063 |     0.051 |       0.049 |       0.049 |       0.048 |       0.056 |
| TCQR-R (beta=0.1)  |    0.101 |     0.1   |       0.098 |       0.094 |       0.061 |       0.105 |
| TCQR-R (beta=0.2)  |    0.178 |     0.198 |       0.198 |       0.191 |       0.138 |       0.202 |

At matched mean over-reservation (TCQR's alpha swept 0.02-0.30, interpolated; NaN = outside TCQR's range)
|   beta |   over-reservation (pp) |   TCQR-R shortfall |   TCQR shortfall at same over |   TCQR-R severe |   TCQR severe at same over |   TCQR-R violation |   TCQR violation at same over |
|-------:|------------------------:|-------------------:|------------------------------:|----------------:|---------------------------:|-------------------:|------------------------------:|
|   0.05 |                  8.9498 |             0.0525 |                        0.0619 |          0.0007 |                     0.0011 |             0.0353 |                        0.04   |
|   0.1  |                  7.8218 |             0.0931 |                        0.0694 |          0.0015 |                     0.0012 |             0.0627 |                        0.0439 |
|   0.2  |                  6.5213 |             0.1841 |                        0.118  |          0.0055 |                     0.0037 |             0.1175 |                        0.0689 |

Risk-control bound holds in 54/54 platform x seed x beta runs; bound < 0.5 pp (informative) in 54.

### E13 per-driver risk levels, inputs L1 (pooled over vehicles in each profile, 3 seeds)
| profile   |   vehicles |   trips |   target upper miss |   upper_miss |   violation |   unnecessary |
|:----------|-----------:|--------:|--------------------:|-------------:|------------:|--------------:|
| cautious  |          9 |     726 |                0.02 |       0.0165 |      0.0004 |        0.2445 |
| relaxed   |          9 |    1049 |                0.1  |       0.0941 |      0.0057 |        0.1332 |
| standard  |          9 |     700 |                0.05 |       0.0429 |      0.0011 |        0.1865 |

Per-vehicle Theorem 1 check: holds for 81/81 vehicle x seed streams. Vehicles with >= 100 trips: 10, mean |upper miss - alpha/2| = 0.011 (max 0.046).

| vehicle   | profile   |   alpha |   T |   upper_miss |   abs_err |
|:----------|:----------|--------:|----:|-------------:|----------:|
| VED_569   | cautious  |    0.04 | 161 |        0.012 |     0.008 |
| VED_457   | cautious  |    0.04 | 182 |        0.022 |     0.002 |
| VED_10    | cautious  |    0.04 | 189 |        0.023 |     0.003 |
| VED_550   | relaxed   |    0.2  | 277 |        0.087 |     0.013 |
| VED_455   | relaxed   |    0.2  | 286 |        0.092 |     0.008 |
| VED_371   | relaxed   |    0.2  | 288 |        0.105 |     0.005 |
| VED_388   | standard  |    0.1  | 116 |        0.078 |     0.028 |
| VED_11    | standard  |    0.1  | 126 |        0.05  |     0     |
| VED_561   | standard  |    0.1  | 163 |        0.004 |     0.046 |
| VED_537   | standard  |    0.1  | 182 |        0.049 |     0.001 |
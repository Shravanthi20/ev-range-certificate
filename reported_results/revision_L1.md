# Revision analyses (Extensions V), inputs L1

A3 MAE (3 seeds, macro): 3.308. Full-range counts are summed over the six platforms and averaged over seeds.

## E15/E17 calibrators on the same A3 band (3 seeds, macro)
|                                    |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   width |   full_range_all |   full_range_first20 |
|:-----------------------------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|--------:|-----------------:|---------------------:|
| A3 raw band                        |      0.825 |            0.697 |     0.692 |                    0.692 |    23.534 |        0.101 |  10.407 |            4     |                0     |
| Source-only CQR                    |      0.98  |            0.931 |     0.933 |                    0.933 |    36.082 |        0.015 |  31.581 |            4.667 |                0     |
| RECAL (target-only)                |      0.913 |            0.901 |     0.992 |                    1     |    32.962 |        0.041 |  25.795 |          118     |              114     |
| ACI (target-only, symmetric)       |      0.915 |            0.895 |     0.978 |                    0.96  |    26.581 |        0.045 |  19.398 |           58     |               54     |
| CQRmix (= TCQR, tails pooled)      |      0.909 |            0.89  |     0.892 |                    0.892 |    21.869 |        0.051 |  14.143 |            4     |                0     |
| TCQR without source scores         |      0.909 |            0.895 |     0.981 |                    0.926 |    32.187 |        0.043 |  24.647 |          106     |              102     |
| TCQR without online update         |      0.917 |            0.907 |     0.931 |                    0.931 |    22.101 |        0.042 |  14.753 |            4     |                0     |
| TCQR                               |      0.907 |            0.896 |     0.936 |                    0.926 |    22.331 |        0.045 |  14.824 |           11     |                7     |
| Conformal PID lr=1.0 zero start    |      0.896 |            0.848 |     0.794 |                    0.59  |    44.621 |        0.049 |  35.834 |          119     |               31     |
| Conformal PID lr=1.0 source start  |      0.896 |            0.857 |     0.794 |                    0.633 |    43.255 |        0.05  |  34.489 |          102     |               25.333 |
| Conformal PID lr=0.5 zero start    |      0.897 |            0.862 |     0.794 |                    0.794 |    34.832 |        0.048 |  26.711 |            9.333 |                0.667 |
| Conformal PID lr=0.5 source start  |      0.897 |            0.862 |     0.8   |                    0.798 |    34.211 |        0.048 |  26.504 |           11     |                1.667 |
| Conformal PID lr=0.1 zero start    |      0.899 |            0.867 |     0.847 |                    0.847 |    22.687 |        0.049 |  14.505 |            4.333 |                0     |
| Conformal PID lr=0.1 source start  |      0.902 |            0.886 |     0.869 |                    0.869 |    22.703 |        0.047 |  14.439 |            4     |                0     |
| Conformal PID lr=0.05 zero start   |      0.889 |            0.862 |     0.811 |                    0.811 |    22.082 |        0.057 |  13.345 |            4     |                0     |
| Conformal PID lr=0.05 source start |      0.896 |            0.877 |     0.836 |                    0.836 |    21.979 |        0.053 |  13.464 |            4     |                0     |

Conformal PID setting closest to target (chosen on the TEST results, favours PID): **Conformal PID lr=0.1 zero start**

## E19/E20 reserve decisions under SOC_start = R + upper bound (3 seeds, macro)
|                                    |   upper_miss |   severe |   shortfall |   over_reservation |   infeasible_share |
|:-----------------------------------|-------------:|---------:|------------:|-------------------:|-------------------:|
| A3 raw band                        |       0.1005 |   0.0215 |      0.3623 |             5.4161 |             0.001  |
| Source-only CQR                    |       0.0152 |   0.0053 |      0.096  |            12.6343 |             0.0013 |
| RECAL (target-only)                |       0.041  |   0.0034 |      0.1242 |            17.1423 |             0.114  |
| ACI (target-only, symmetric)       |       0.0448 |   0.0041 |      0.1315 |            11.5568 |             0.0548 |
| CQRmix (= TCQR, tails pooled)      |       0.0506 |   0.0062 |      0.16   |             7.0916 |             0.001  |
| TCQR without source scores         |       0.0433 |   0.0036 |      0.1276 |            16.4553 |             0.1021 |
| TCQR without online update         |       0.0418 |   0.0036 |      0.1307 |             8.033  |             0.001  |
| TCQR                               |       0.0448 |   0.0038 |      0.1369 |             8.2035 |             0.0075 |
| Conformal PID lr=1.0 zero start    |       0.0489 |   0.0086 |      0.1343 |            24.4419 |             0.1287 |
| Conformal PID lr=1.0 source start  |       0.05   |   0.0075 |      0.1282 |            23.1766 |             0.1223 |
| Conformal PID lr=0.5 zero start    |       0.0484 |   0.0073 |      0.1292 |            17.8745 |             0.0327 |
| Conformal PID lr=0.5 source start  |       0.0484 |   0.0072 |      0.1211 |            17.3572 |             0.0359 |
| Conformal PID lr=0.1 zero start    |       0.0489 |   0.0066 |      0.1554 |             8.0011 |             0.001  |
| Conformal PID lr=0.1 source start  |       0.0472 |   0.0065 |      0.155  |             8.0185 |             0.001  |
| Conformal PID lr=0.05 zero start   |       0.0568 |   0.0088 |      0.1808 |             7.1227 |             0.001  |
| Conformal PID lr=0.05 source start |       0.0531 |   0.0065 |      0.1717 |             7.2292 |             0.001  |

## E20 paired block bootstrap, per-trip outcomes averaged over 3 seeds (mean [95% CI]; negative = TCQR lower)
|                                            | d Winkler                  | d |coverage-0.9|        | d upper miss (= violation)   |
|:-------------------------------------------|:---------------------------|:------------------------|:-----------------------------|
| TCQR minus A3 raw band                     | -1.217 [-3.546, +0.806]    | -0.058 [-0.084, -0.032] | -0.056 [-0.074, -0.040]      |
| TCQR minus RECAL (target-only)             | -10.665 [-15.837, -6.262]  | -0.003 [-0.011, +0.007] | +0.004 [-0.001, +0.010]      |
| TCQR minus ACI (target-only, symmetric)    | -4.323 [-7.787, -1.698]    | -0.008 [-0.016, +0.001] | +0.000 [-0.006, +0.008]      |
| TCQR minus CQRmix (= TCQR, tails pooled)   | +0.483 [+0.004, +1.016]    | -0.002 [-0.012, +0.007] | -0.006 [-0.012, +0.000]      |
| TCQR minus Source-only CQR                 | -13.645 [-15.429, -10.932] | -0.063 [-0.078, -0.042] | +0.030 [+0.017, +0.042]      |
| TCQR minus Conformal PID lr=0.1 zero start | -0.330 [-1.093, +0.521]    | +0.001 [-0.011, +0.013] | -0.004 [-0.010, +0.002]      |

## E20 per-platform coverage with 95% block-bootstrap intervals (3-seed mean)
|           | A3 raw band          | TCQR                 |
|:----------|:---------------------|:---------------------|
| BMW_i3    | 0.838 [0.736, 0.900] | 0.900 [0.788, 0.969] |
| Leaf_EV   | 0.806 [0.778, 0.835] | 0.902 [0.880, 0.922] |
| PHEV_1.4L | 0.853 [0.829, 0.874] | 0.907 [0.891, 0.923] |
| PHEV_1.5L | 0.884 [0.853, 0.912] | 0.911 [0.881, 0.939] |
| PHEV_1.8L | 0.697 [0.589, 0.791] | 0.927 [0.878, 0.968] |
| PHEV_2.0L | 0.871 [0.851, 0.892] | 0.896 [0.878, 0.913] |

## E21 bound sizes (Theorem 1: max |avg miss - alpha/2|; Theorem 2: max excess over beta, pp)
|           |   trips |   thm1_bound |   thm2_excess_pp |
|:----------|--------:|-------------:|-----------------:|
| BMW_i3    |      70 |        1.371 |            1.857 |
| Leaf_EV   |     485 |        0.198 |            0.268 |
| PHEV_1.4L |     791 |        0.121 |            0.164 |
| PHEV_1.5L |     184 |        0.522 |            0.707 |
| PHEV_1.8L |      87 |        1.103 |            1.494 |
| PHEV_2.0L |     861 |        0.111 |            0.151 |

## Figure 7 facts (seed 0, finite offsets only, pp)
|           |   first_offset |   max_offset_first20 |   median_offset_trips21_60 |   full_range_trips |
|:----------|---------------:|---------------------:|---------------------------:|-------------------:|
| BMW_i3    |           7.17 |                 7.17 |                       2.08 |                  0 |
| Leaf_EV   |           9.22 |                 9.22 |                       1.33 |                  0 |
| PHEV_1.4L |           7.37 |                 7.37 |                       3.26 |                  4 |
| PHEV_1.5L |           7.54 |                 7.54 |                      -0.08 |                  0 |
| PHEV_1.8L |           7.45 |                13    |                      10.01 |                  3 |
| PHEV_2.0L |           6.21 |                17.78 |                       6.79 |                  4 |

## E18 sensitivity of TCQR (3 seeds, macro)
|               |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   full_range_first20 |
|:--------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|---------------------:|
| m0 = 5        |      0.91  |            0.896 |     0.989 |                    0.972 |    28.931 |        0.043 |               72     |
| m0 = 10       |      0.911 |            0.896 |     0.978 |                    0.963 |    26.347 |        0.043 |               48     |
| m0 = 20       |      0.907 |            0.896 |     0.936 |                    0.926 |    22.331 |        0.045 |                7     |
| m0 = 50       |      0.903 |            0.895 |     0.889 |                    0.88  |    21.839 |        0.047 |                2.333 |
| m0 = 100      |      0.901 |            0.885 |     0.872 |                    0.872 |    22.085 |        0.05  |                0     |
| W = 50        |      0.906 |            0.899 |     0.936 |                    0.926 |    22.293 |        0.047 |                7     |
| W = 100       |      0.908 |            0.897 |     0.936 |                    0.926 |    22.34  |        0.044 |                7     |
| W = 200       |      0.907 |            0.896 |     0.936 |                    0.926 |    22.331 |        0.045 |                7     |
| W = 500       |      0.907 |            0.895 |     0.936 |                    0.926 |    22.333 |        0.045 |                7     |
| gamma = 0.005 |      0.909 |            0.897 |     0.936 |                    0.935 |    22.087 |        0.044 |                1.333 |
| gamma = 0.01  |      0.907 |            0.896 |     0.936 |                    0.926 |    22.331 |        0.045 |                7     |
| gamma = 0.02  |      0.905 |            0.897 |     0.939 |                    0.931 |    23.554 |        0.046 |                9     |
| gamma = 0.05  |      0.905 |            0.896 |     0.928 |                    0.901 |    28.751 |        0.045 |               27.667 |
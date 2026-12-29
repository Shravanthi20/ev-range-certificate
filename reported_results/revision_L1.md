# Revision analyses (Extensions V), inputs L1

A3 MAE (3 seeds, macro): 3.025. Full-range counts are summed over the six platforms and averaged over seeds.

## E15/E17 calibrators on the same A3 band (3 seeds, macro)
|                                    |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   width |   full_range_all |   full_range_first20 |
|:-----------------------------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|--------:|-----------------:|---------------------:|
| A3 raw band                        |      0.805 |            0.556 |     0.669 |                    0.669 |    19.538 |        0.111 |   9.462 |            2     |                    0 |
| Source-only CQR                    |      0.974 |            0.858 |     0.914 |                    0.914 |    23.31  |        0.021 |  21.794 |            3     |                    0 |
| RECAL (target-only)                |      0.914 |            0.901 |     0.997 |                    0.944 |    26.899 |        0.043 |  24.507 |          116.333 |                  114 |
| ACI (target-only, symmetric)       |      0.912 |            0.882 |     0.986 |                    0.975 |    20.7   |        0.049 |  18.436 |           56.333 |                   54 |
| CQRmix (= TCQR, tails pooled)      |      0.908 |            0.897 |     0.878 |                    0.878 |    16.162 |        0.055 |  13.39  |            2.333 |                    0 |
| TCQR without source scores         |      0.909 |            0.897 |     0.994 |                    0.963 |    25.728 |        0.043 |  23.228 |          109.667 |                  102 |
| TCQR without online update         |      0.914 |            0.889 |     0.922 |                    0.922 |    16.132 |        0.042 |  13.523 |            2.333 |                    0 |
| TCQR                               |      0.91  |            0.897 |     0.931 |                    0.923 |    16.324 |        0.044 |  13.666 |            9.333 |                    7 |
| Conformal PID lr=1.0 zero start    |      0.897 |            0.877 |     0.833 |                    0.833 |    29.465 |        0.05  |  25.028 |            5     |                    0 |
| Conformal PID lr=1.0 source start  |      0.898 |            0.877 |     0.831 |                    0.831 |    29.32  |        0.05  |  24.958 |            4.333 |                    0 |
| Conformal PID lr=0.5 zero start    |      0.898 |            0.873 |     0.844 |                    0.844 |    20.655 |        0.049 |  17.15  |            3.667 |                    0 |
| Conformal PID lr=0.5 source start  |      0.899 |            0.882 |     0.85  |                    0.85  |    20.674 |        0.048 |  17.141 |            3.667 |                    0 |
| Conformal PID lr=0.1 zero start    |      0.887 |            0.839 |     0.808 |                    0.808 |    16.676 |        0.059 |  12.497 |            3     |                    0 |
| Conformal PID lr=0.1 source start  |      0.891 |            0.847 |     0.833 |                    0.833 |    16.509 |        0.057 |  12.707 |            2.667 |                    0 |
| Conformal PID lr=0.05 zero start   |      0.878 |            0.797 |     0.778 |                    0.778 |    16.619 |        0.066 |  11.792 |            2.667 |                    0 |
| Conformal PID lr=0.05 source start |      0.885 |            0.805 |     0.797 |                    0.797 |    16.377 |        0.061 |  12.065 |            2.667 |                    0 |

Conformal PID setting closest to target (chosen on the TEST results, favours PID): **Conformal PID lr=0.5 source start**

## E19/E20 reserve decisions under SOC_start = R + upper bound (3 seeds, macro)
|                                    |   upper_miss |   severe |   shortfall |   over_reservation |   infeasible_share |
|:-----------------------------------|-------------:|---------:|------------:|-------------------:|-------------------:|
| A3 raw band                        |       0.1109 |   0.026  |      0.3572 |             4.9194 |             0.0007 |
| Source-only CQR                    |       0.0205 |   0.0056 |      0.0683 |            11.1844 |             0.001  |
| RECAL (target-only)                |       0.0433 |   0.0009 |      0.0585 |            16.726  |             0.1151 |
| ACI (target-only, symmetric)       |       0.0488 |   0.0009 |      0.0697 |            10.9844 |             0.0549 |
| CQRmix (= TCQR, tails pooled)      |       0.0553 |   0.003  |      0.0989 |             6.6285 |             0.0007 |
| TCQR without source scores         |       0.0429 |   0.001  |      0.0617 |            15.6764 |             0.1049 |
| TCQR without online update         |       0.0421 |   0.001  |      0.0672 |             7.5361 |             0.0007 |
| TCQR                               |       0.0436 |   0.0011 |      0.0671 |             7.7382 |             0.0072 |
| Conformal PID lr=1.0 zero start    |       0.05   |   0.005  |      0.1102 |            14.8009 |             0.0018 |
| Conformal PID lr=1.0 source start  |       0.0498 |   0.0059 |      0.109  |            14.7503 |             0.0019 |
| Conformal PID lr=0.5 zero start    |       0.0494 |   0.0054 |      0.0966 |             9.4113 |             0.0009 |
| Conformal PID lr=0.5 source start  |       0.0485 |   0.0046 |      0.0945 |             9.5291 |             0.0008 |
| Conformal PID lr=0.1 zero start    |       0.0594 |   0.0071 |      0.1305 |             6.6767 |             0.0007 |
| Conformal PID lr=0.1 source start  |       0.0569 |   0.0065 |      0.1187 |             6.7901 |             0.0007 |
| Conformal PID lr=0.05 zero start   |       0.066  |   0.0077 |      0.1585 |             6.2858 |             0.0007 |
| Conformal PID lr=0.05 source start |       0.0615 |   0.0076 |      0.145  |             6.3664 |             0.0007 |

## E20 paired block bootstrap, per-trip outcomes averaged over 3 seeds (mean [95% CI]; negative = TCQR lower)
|                                              | d Winkler                 | d |coverage-0.9|        | d upper miss (= violation)   |
|:---------------------------------------------|:--------------------------|:------------------------|:-----------------------------|
| TCQR minus A3 raw band                       | -3.201 [-6.025, -0.815]   | -0.080 [-0.105, -0.055] | -0.067 [-0.087, -0.048]      |
| TCQR minus RECAL (target-only)               | -10.612 [-15.991, -6.018] | -0.002 [-0.009, +0.005] | +0.000 [-0.004, +0.006]      |
| TCQR minus ACI (target-only, symmetric)      | -4.457 [-7.978, -1.721]   | -0.008 [-0.021, +0.003] | -0.005 [-0.012, +0.003]      |
| TCQR minus CQRmix (= TCQR, tails pooled)     | +0.185 [-0.354, +0.756]   | -0.000 [-0.013, +0.011] | -0.011 [-0.020, -0.004]      |
| TCQR minus Source-only CQR                   | -6.975 [-7.916, -6.154]   | -0.072 [-0.090, -0.057] | +0.023 [+0.007, +0.037]      |
| TCQR minus Conformal PID lr=0.5 source start | -4.362 [-5.177, -3.523]   | +0.004 [-0.008, +0.015] | -0.005 [-0.015, +0.004]      |

## E20 per-platform coverage with 95% block-bootstrap intervals (3-seed mean)
|           | A3 raw band          | TCQR                 |
|:----------|:---------------------|:---------------------|
| BMW_i3    | 0.853 [0.797, 0.920] | 0.922 [0.886, 0.966] |
| Leaf_EV   | 0.808 [0.782, 0.835] | 0.900 [0.875, 0.923] |
| PHEV_1.4L | 0.855 [0.833, 0.876] | 0.905 [0.888, 0.922] |
| PHEV_1.5L | 0.891 [0.856, 0.922] | 0.915 [0.884, 0.945] |
| PHEV_1.8L | 0.556 [0.453, 0.652] | 0.923 [0.861, 0.973] |
| PHEV_2.0L | 0.864 [0.843, 0.885] | 0.897 [0.879, 0.914] |

## E21 bound sizes (Theorem 1: max |avg miss - alpha/2|; Theorem 2: max excess over beta, pp)
|           |   trips |   thm1_bound |   thm2_excess_pp |
|:----------|--------:|-------------:|-----------------:|
| BMW_i3    |      68 |        1.412 |            1.912 |
| Leaf_EV   |     485 |        0.198 |            0.268 |
| PHEV_1.4L |     791 |        0.121 |            0.164 |
| PHEV_1.5L |     184 |        0.522 |            0.707 |
| PHEV_1.8L |      87 |        1.103 |            1.494 |
| PHEV_2.0L |     860 |        0.112 |            0.151 |

## Figure 7 facts (seed 0, finite offsets only, pp)
|           |   first_offset |   max_offset_first20 |   median_offset_trips21_60 |   full_range_trips |
|:----------|---------------:|---------------------:|---------------------------:|-------------------:|
| BMW_i3    |           6    |                 6    |                       2.09 |                  0 |
| Leaf_EV   |           8.25 |                 8.25 |                       1.12 |                  0 |
| PHEV_1.4L |           5.86 |                 5.86 |                       3.32 |                  3 |
| PHEV_1.5L |           6.45 |                 6.45 |                      -0.17 |                  0 |
| PHEV_1.8L |           6.57 |                13.23 |                      10.68 |                  3 |
| PHEV_2.0L |           6.21 |                17.78 |                       7.21 |                  4 |

## E18 sensitivity of TCQR (3 seeds, macro)
|               |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   full_range_first20 |
|:--------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|---------------------:|
| m0 = 5        |      0.909 |            0.897 |     0.997 |                    0.993 |    22.555 |        0.044 |               72     |
| m0 = 10       |      0.91  |            0.897 |     0.975 |                    0.958 |    20.296 |        0.043 |               48     |
| m0 = 20       |      0.91  |            0.897 |     0.931 |                    0.923 |    16.324 |        0.044 |                7     |
| m0 = 50       |      0.904 |            0.889 |     0.883 |                    0.876 |    16.119 |        0.048 |                2.333 |
| m0 = 100      |      0.9   |            0.862 |     0.853 |                    0.853 |    16.462 |        0.05  |                0     |
| W = 50        |      0.908 |            0.9   |     0.931 |                    0.923 |    16.336 |        0.046 |                7     |
| W = 100       |      0.911 |            0.898 |     0.931 |                    0.923 |    16.372 |        0.043 |                7     |
| W = 200       |      0.91  |            0.897 |     0.931 |                    0.923 |    16.324 |        0.044 |                7     |
| W = 500       |      0.911 |            0.896 |     0.931 |                    0.923 |    16.318 |        0.044 |                7     |
| gamma = 0.005 |      0.909 |            0.898 |     0.928 |                    0.926 |    16.188 |        0.044 |                1.667 |
| gamma = 0.01  |      0.91  |            0.897 |     0.931 |                    0.923 |    16.324 |        0.044 |                7     |
| gamma = 0.02  |      0.906 |            0.898 |     0.939 |                    0.932 |    17.217 |        0.046 |                9     |
| gamma = 0.05  |      0.903 |            0.9   |     0.933 |                    0.922 |    26.645 |        0.048 |               29.333 |
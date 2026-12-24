# Revision analyses (Extensions V), inputs L1

A3 MAE (3 seeds, macro): 2.889. Full-range counts are summed over the six platforms and averaged over seeds.

## E15/E17 calibrators on the same A3 band (3 seeds, macro)
|                                    |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   width |   full_range_all |   full_range_first20 |
|:-----------------------------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|--------:|-----------------:|---------------------:|
| A3 raw band                        |      0.818 |            0.64  |     0.683 |                    0.683 |    17.962 |        0.1   |   9.687 |            2     |                    0 |
| Source-only CQR                    |      0.984 |            0.92  |     0.936 |                    0.936 |    23.538 |        0.014 |  22.599 |            3     |                    0 |
| RECAL (target-only)                |      0.918 |            0.9   |     0.997 |                    0.944 |    26.772 |        0.042 |  24.584 |          116.333 |                  114 |
| ACI (target-only, symmetric)       |      0.91  |            0.882 |     0.986 |                    0.975 |    20.654 |        0.05  |  18.332 |           56.333 |                   54 |
| CQRmix (= TCQR, tails pooled)      |      0.908 |            0.896 |     0.889 |                    0.889 |    15.947 |        0.053 |  13.154 |            2.333 |                    0 |
| TCQR without source scores         |      0.91  |            0.897 |     0.989 |                    0.926 |    25.755 |        0.042 |  23.339 |          109.667 |                  102 |
| TCQR without online update         |      0.916 |            0.897 |     0.922 |                    0.922 |    16.019 |        0.043 |  13.601 |            2.333 |                    0 |
| TCQR                               |      0.909 |            0.897 |     0.931 |                    0.922 |    16.292 |        0.044 |  13.761 |            9.333 |                    7 |
| Conformal PID lr=1.0 zero start    |      0.897 |            0.877 |     0.833 |                    0.833 |    28.997 |        0.051 |  24.568 |            4     |                    0 |
| Conformal PID lr=1.0 source start  |      0.897 |            0.877 |     0.833 |                    0.833 |    29.001 |        0.05  |  24.875 |            3     |                    0 |
| Conformal PID lr=0.5 zero start    |      0.897 |            0.873 |     0.844 |                    0.844 |    20.637 |        0.049 |  17.24  |            3.667 |                    0 |
| Conformal PID lr=0.5 source start  |      0.9   |            0.882 |     0.853 |                    0.853 |    20.631 |        0.048 |  17.097 |            3.667 |                    0 |
| Conformal PID lr=0.1 zero start    |      0.889 |            0.851 |     0.814 |                    0.814 |    16.573 |        0.058 |  12.491 |            3     |                    0 |
| Conformal PID lr=0.1 source start  |      0.894 |            0.854 |     0.842 |                    0.842 |    16.405 |        0.056 |  12.676 |            2.667 |                    0 |
| Conformal PID lr=0.05 zero start   |      0.882 |            0.816 |     0.792 |                    0.792 |    16.346 |        0.064 |  11.711 |            2.667 |                    0 |
| Conformal PID lr=0.05 source start |      0.889 |            0.824 |     0.811 |                    0.811 |    16.167 |        0.059 |  12.033 |            2.667 |                    0 |

Conformal PID setting closest to target (chosen on the TEST results, favours PID): **Conformal PID lr=0.5 source start**

## E19/E20 reserve decisions under SOC_start = R + upper bound (3 seeds, macro)
|                                    |   upper_miss |   severe |   shortfall |   over_reservation |   infeasible_share |
|:-----------------------------------|-------------:|---------:|------------:|-------------------:|-------------------:|
| A3 raw band                        |       0.1001 |   0.0215 |      0.2897 |             5.0335 |             0.0007 |
| Source-only CQR                    |       0.0135 |   0.0024 |      0.044  |            11.4276 |             0.001  |
| RECAL (target-only)                |       0.0425 |   0.0009 |      0.0595 |            16.7417 |             0.1151 |
| ACI (target-only, symmetric)       |       0.0498 |   0.0009 |      0.0747 |            10.9879 |             0.0549 |
| CQRmix (= TCQR, tails pooled)      |       0.0535 |   0.0036 |      0.1006 |             6.5792 |             0.0007 |
| TCQR without source scores         |       0.0425 |   0.001  |      0.0635 |            15.6724 |             0.1049 |
| TCQR without online update         |       0.0432 |   0.001  |      0.0667 |             7.5737 |             0.0007 |
| TCQR                               |       0.0441 |   0.0012 |      0.0699 |             7.7477 |             0.0072 |
| Conformal PID lr=1.0 zero start    |       0.0509 |   0.0055 |      0.1149 |            14.2868 |             0.0013 |
| Conformal PID lr=1.0 source start  |       0.0503 |   0.0055 |      0.1066 |            14.5157 |             0.0014 |
| Conformal PID lr=0.5 zero start    |       0.0495 |   0.0048 |      0.095  |             9.4513 |             0.0008 |
| Conformal PID lr=0.5 source start  |       0.0479 |   0.0039 |      0.0998 |             9.3442 |             0.0008 |
| Conformal PID lr=0.1 zero start    |       0.058  |   0.0083 |      0.1373 |             6.6201 |             0.0007 |
| Conformal PID lr=0.1 source start  |       0.0558 |   0.0074 |      0.1233 |             6.7443 |             0.0007 |
| Conformal PID lr=0.05 zero start   |       0.0639 |   0.0084 |      0.1578 |             6.1778 |             0.0007 |
| Conformal PID lr=0.05 source start |       0.059  |   0.0083 |      0.1434 |             6.3233 |             0.0007 |

## E20 paired block bootstrap, per-trip outcomes averaged over 3 seeds (mean [95% CI]; negative = TCQR lower)
|                                              | d Winkler                 | d |coverage-0.9|        | d upper miss (= violation)   |
|:---------------------------------------------|:--------------------------|:------------------------|:-----------------------------|
| TCQR minus A3 raw band                       | -1.669 [-3.939, +0.288]   | -0.067 [-0.094, -0.041] | -0.056 [-0.075, -0.039]      |
| TCQR minus RECAL (target-only)               | -10.518 [-15.861, -5.886] | -0.006 [-0.013, +0.002] | +0.002 [-0.003, +0.007]      |
| TCQR minus ACI (target-only, symmetric)      | -4.443 [-7.985, -1.751]   | -0.008 [-0.021, +0.003] | -0.005 [-0.012, +0.002]      |
| TCQR minus CQRmix (= TCQR, tails pooled)     | +0.367 [-0.105, +0.860]   | -0.001 [-0.013, +0.009] | -0.009 [-0.016, -0.003]      |
| TCQR minus Source-only CQR                   | -7.241 [-7.893, -6.626]   | -0.071 [-0.084, -0.059] | +0.030 [+0.016, +0.042]      |
| TCQR minus Conformal PID lr=0.5 source start | -4.339 [-5.019, -3.590]   | +0.003 [-0.008, +0.014] | -0.004 [-0.014, +0.005]      |

## E20 per-platform coverage with 95% block-bootstrap intervals (3-seed mean)
|           | A3 raw band          | TCQR                 |
|:----------|:---------------------|:---------------------|
| BMW_i3    | 0.858 [0.808, 0.920] | 0.922 [0.884, 0.969] |
| Leaf_EV   | 0.807 [0.780, 0.833] | 0.901 [0.878, 0.922] |
| PHEV_1.4L | 0.855 [0.833, 0.876] | 0.905 [0.889, 0.922] |
| PHEV_1.5L | 0.884 [0.846, 0.915] | 0.904 [0.874, 0.933] |
| PHEV_1.8L | 0.640 [0.523, 0.750] | 0.923 [0.862, 0.971] |
| PHEV_2.0L | 0.866 [0.845, 0.886] | 0.897 [0.879, 0.913] |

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
| BMW_i3    |           6    |                 6    |                       0.73 |                  0 |
| Leaf_EV   |           8.25 |                 8.25 |                       1.12 |                  0 |
| PHEV_1.4L |           5.86 |                 5.86 |                       3.32 |                  3 |
| PHEV_1.5L |           6.52 |                 6.52 |                      -0.46 |                  0 |
| PHEV_1.8L |           7.02 |                11.98 |                       9.58 |                  3 |
| PHEV_2.0L |           6.21 |                17.78 |                       7.21 |                  4 |

## E18 sensitivity of TCQR (3 seeds, macro)
|               |   coverage |   worst_platform |   first20 |   first20_excl_fullrange |   winkler |   upper_miss |   full_range_first20 |
|:--------------|-----------:|-----------------:|----------:|-------------------------:|----------:|-------------:|---------------------:|
| m0 = 5        |      0.911 |            0.897 |     0.994 |                    0.986 |    22.58  |        0.042 |               72     |
| m0 = 10       |      0.909 |            0.897 |     0.972 |                    0.954 |    20.269 |        0.043 |               48     |
| m0 = 20       |      0.909 |            0.897 |     0.931 |                    0.922 |    16.292 |        0.044 |                7     |
| m0 = 50       |      0.906 |            0.897 |     0.886 |                    0.879 |    16.024 |        0.047 |                2.333 |
| m0 = 100      |      0.901 |            0.874 |     0.858 |                    0.858 |    16.238 |        0.05  |                0     |
| W = 50        |      0.908 |            0.9   |     0.931 |                    0.922 |    16.428 |        0.047 |                7     |
| W = 100       |      0.91  |            0.898 |     0.931 |                    0.922 |    16.337 |        0.044 |                7     |
| W = 200       |      0.909 |            0.897 |     0.931 |                    0.922 |    16.292 |        0.044 |                7     |
| W = 500       |      0.909 |            0.896 |     0.931 |                    0.922 |    16.289 |        0.044 |                7     |
| gamma = 0.005 |      0.91  |            0.898 |     0.931 |                    0.929 |    16.083 |        0.044 |                1.333 |
| gamma = 0.01  |      0.909 |            0.897 |     0.931 |                    0.922 |    16.292 |        0.044 |                7     |
| gamma = 0.02  |      0.906 |            0.898 |     0.939 |                    0.931 |    16.986 |        0.046 |                9     |
| gamma = 0.05  |      0.904 |            0.9   |     0.933 |                    0.918 |    24.793 |        0.048 |               29.333 |
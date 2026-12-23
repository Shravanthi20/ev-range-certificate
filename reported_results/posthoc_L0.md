### E6/E7 at alpha=0.10, inputs L0 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.813 |  9.94  |    25.343 |        0.112 |     0.686 |        0.693 |      0.118 |            0.575 |
| TCQR        |  0.912 | 14.673 |    22.615 |        0.041 |     0.928 |        0.827 |      0.049 |            0.895 |
| TCQR-G      |  0.922 | 17.778 |    24.905 |        0.042 |     0.936 |        0.84  |      0.046 |            0.904 |
| TCQR-P      |  0.911 | 16.725 |    24.334 |        0.042 |     0.925 |        0.834 |      0.048 |            0.896 |
| TCQR-V      |  0.918 | 14.829 |    22.684 |        0.04  |     0.933 |        0.839 |      0.046 |            0.902 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.778-0.869); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.801, 1.987]  | [-0.012, 0.007]  | [-0.002, 0.004]  |
| TCQR-V minus TCQR        | [-0.292, 0.623] | [-0.005, 0.010]  | [-0.005, 0.006]  |
| TCQR-G minus TCQR        | [0.389, 4.537]  | [-0.011, 0.017]  | [-0.004, 0.016]  |
| TCQR-P minus A3 raw band | [-4.215, 1.836] | [-0.091, -0.028] | [-0.090, -0.046] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.77  |                               0.153 |                                              18   |                                           0 |
| TCQR        |                             0.888 |                               0.076 |                                              10   |                                           0 |
| TCQR-V      |                             0.878 |                               0.077 |                                              11.5 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0113 |        0.1362 |
| CQRmix            |    0.02 |      0.0001 |        0.3337 |
| CQRmix            |    0.04 |      0.0004 |        0.2563 |
| CQRmix            |    0.06 |      0.0014 |        0.2097 |
| CQRmix            |    0.1  |      0.0022 |        0.1764 |
| CQRmix            |    0.14 |      0.0038 |        0.1593 |
| CQRmix            |    0.2  |      0.0065 |        0.1418 |
| CQRmix            |    0.3  |      0.01   |        0.1192 |
| Source-only CQR   |    0.02 |      0      |        0.7137 |
| Source-only CQR   |    0.04 |      0      |        0.7137 |
| Source-only CQR   |    0.06 |      0      |        0.7137 |
| Source-only CQR   |    0.1  |      0.0031 |        0.3218 |
| Source-only CQR   |    0.14 |      0.0074 |        0.1943 |
| Source-only CQR   |    0.2  |      0.0098 |        0.1525 |
| Source-only CQR   |    0.3  |      0.0118 |        0.1291 |
| TCQR              |    0.02 |      0.0001 |        0.4064 |
| TCQR              |    0.04 |      0.0004 |        0.3122 |
| TCQR              |    0.06 |      0.0006 |        0.2491 |
| TCQR              |    0.1  |      0.0015 |        0.1911 |
| TCQR              |    0.14 |      0.0027 |        0.1709 |
| TCQR              |    0.2  |      0.0038 |        0.1519 |
| TCQR              |    0.3  |      0.0074 |        0.1308 |
| TCQR-G            |    0.02 |      0.0001 |        0.4958 |
| TCQR-G            |    0.04 |      0.0003 |        0.3827 |
| TCQR-G            |    0.06 |      0.0006 |        0.2992 |
| TCQR-G            |    0.1  |      0.002  |        0.2094 |
| TCQR-G            |    0.14 |      0.0036 |        0.186  |
| TCQR-G            |    0.2  |      0.0055 |        0.1574 |
| TCQR-G            |    0.3  |      0.0092 |        0.1324 |
| Target-only recal |    0.02 |      0.0001 |        0.4316 |
| Target-only recal |    0.04 |      0.0004 |        0.3578 |
| Target-only recal |    0.06 |      0.0005 |        0.3183 |
| Target-only recal |    0.1  |      0.0009 |        0.2474 |
| Target-only recal |    0.14 |      0.0014 |        0.2152 |
| Target-only recal |    0.2  |      0.0023 |        0.1844 |
| Target-only recal |    0.3  |      0.0041 |        0.1583 |
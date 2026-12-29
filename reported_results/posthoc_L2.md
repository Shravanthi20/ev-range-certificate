### E6/E7 at alpha=0.10, inputs L2 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.808 | 10.737 |    21.179 |        0.117 |     0.669 |        0.701 |      0.113 |            0.582 |
| TCQR        |  0.91  | 15.017 |    18.059 |        0.044 |     0.922 |        0.8   |      0.055 |            0.899 |
| TCQR-G      |  0.91  | 16.048 |    19.046 |        0.048 |     0.914 |        0.81  |      0.052 |            0.87  |
| TCQR-P      |  0.913 | 17.196 |    19.809 |        0.044 |     0.928 |        0.806 |      0.054 |            0.9   |
| TCQR-V      |  0.916 | 15.219 |    17.963 |        0.044 |     0.933 |        0.811 |      0.055 |            0.903 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.778-0.870); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.813, 2.005]  | [-0.013, 0.011]  | [-0.009, 0.008]  |
| TCQR-V minus TCQR        | [-0.425, 0.412] | [-0.003, 0.012]  | [-0.004, 0.006]  |
| TCQR-G minus TCQR        | [0.298, 1.650]  | [-0.006, 0.019]  | [-0.004, 0.011]  |
| TCQR-P minus A3 raw band | [-5.297, 1.014] | [-0.114, -0.052] | [-0.109, -0.060] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.779 |                               0.162 |                                                10 |                                           0 |
| TCQR        |                             0.904 |                               0.07  |                                                10 |                                           0 |
| TCQR-V      |                             0.905 |                               0.065 |                                                10 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0103 |        0.1503 |
| CQRmix            |    0.02 |      0.0003 |        0.3227 |
| CQRmix            |    0.04 |      0.0007 |        0.241  |
| CQRmix            |    0.06 |      0.0018 |        0.2095 |
| CQRmix            |    0.1  |      0.003  |        0.1876 |
| CQRmix            |    0.14 |      0.0049 |        0.1708 |
| CQRmix            |    0.2  |      0.0074 |        0.1533 |
| CQRmix            |    0.3  |      0.0104 |        0.1336 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0015 |        0.3516 |
| Source-only CQR   |    0.14 |      0.0054 |        0.2124 |
| Source-only CQR   |    0.2  |      0.0087 |        0.1669 |
| Source-only CQR   |    0.3  |      0.0116 |        0.1405 |
| TCQR              |    0.02 |      0.0003 |        0.4045 |
| TCQR              |    0.04 |      0.0006 |        0.3117 |
| TCQR              |    0.06 |      0.0007 |        0.2561 |
| TCQR              |    0.1  |      0.0019 |        0.1997 |
| TCQR              |    0.14 |      0.0032 |        0.1817 |
| TCQR              |    0.2  |      0.0046 |        0.164  |
| TCQR              |    0.3  |      0.0084 |        0.1418 |
| TCQR-G            |    0.02 |      0.0001 |        0.5216 |
| TCQR-G            |    0.04 |      0.0003 |        0.4014 |
| TCQR-G            |    0.06 |      0.0008 |        0.3074 |
| TCQR-G            |    0.1  |      0.0021 |        0.2071 |
| TCQR-G            |    0.14 |      0.0043 |        0.1839 |
| TCQR-G            |    0.2  |      0.0065 |        0.1604 |
| TCQR-G            |    0.3  |      0.0103 |        0.1388 |
| Target-only recal |    0.02 |      0.0001 |        0.452  |
| Target-only recal |    0.04 |      0.0005 |        0.3525 |
| Target-only recal |    0.06 |      0.0007 |        0.3073 |
| Target-only recal |    0.1  |      0.0014 |        0.2494 |
| Target-only recal |    0.14 |      0.0021 |        0.2229 |
| Target-only recal |    0.2  |      0.0033 |        0.1925 |
| Target-only recal |    0.3  |      0.0054 |        0.167  |
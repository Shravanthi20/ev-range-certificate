### E6/E7 at alpha=0.10, inputs L2 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.818 | 10.849 |    19.324 |        0.104 |     0.669 |        0.686 |      0.107 |            0.651 |
| TCQR        |  0.913 | 14.796 |    17.697 |        0.043 |     0.931 |        0.812 |      0.051 |            0.898 |
| TCQR-G      |  0.916 | 15.777 |    18.545 |        0.045 |     0.931 |        0.834 |      0.05  |            0.897 |
| TCQR-P      |  0.915 | 17.02  |    19.452 |        0.044 |     0.928 |        0.825 |      0.049 |            0.898 |
| TCQR-V      |  0.918 | 14.925 |    17.522 |        0.044 |     0.933 |        0.829 |      0.049 |            0.907 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.778-0.870); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.482, 1.723]  | [-0.009, 0.011]  | [-0.006, 0.009]  |
| TCQR-V minus TCQR        | [-0.629, 0.142] | [-0.004, 0.012]  | [-0.003, 0.009]  |
| TCQR-G minus TCQR        | [-0.167, 0.959] | [-0.005, 0.022]  | [-0.011, 0.008]  |
| TCQR-P minus A3 raw band | [-2.888, 1.247] | [-0.111, -0.047] | [-0.091, -0.042] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.797 |                               0.146 |                                                10 |                                           0 |
| TCQR        |                             0.899 |                               0.075 |                                                10 |                                           0 |
| TCQR-V      |                             0.902 |                               0.07  |                                                10 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.008  |        0.1537 |
| CQRmix            |    0.02 |      0.0004 |        0.3225 |
| CQRmix            |    0.04 |      0.0008 |        0.2408 |
| CQRmix            |    0.06 |      0.0019 |        0.2081 |
| CQRmix            |    0.1  |      0.0028 |        0.1868 |
| CQRmix            |    0.14 |      0.0047 |        0.1704 |
| CQRmix            |    0.2  |      0.0067 |        0.1541 |
| CQRmix            |    0.3  |      0.0098 |        0.1322 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0011 |        0.3619 |
| Source-only CQR   |    0.14 |      0.004  |        0.2167 |
| Source-only CQR   |    0.2  |      0.0064 |        0.1721 |
| Source-only CQR   |    0.3  |      0.0088 |        0.145  |
| TCQR              |    0.02 |      0.0004 |        0.4079 |
| TCQR              |    0.04 |      0.0007 |        0.3121 |
| TCQR              |    0.06 |      0.0009 |        0.2541 |
| TCQR              |    0.1  |      0.002  |        0.1979 |
| TCQR              |    0.14 |      0.0033 |        0.1798 |
| TCQR              |    0.2  |      0.0048 |        0.1632 |
| TCQR              |    0.3  |      0.0081 |        0.1388 |
| TCQR-G            |    0.02 |      0.0002 |        0.5218 |
| TCQR-G            |    0.04 |      0.0003 |        0.4045 |
| TCQR-G            |    0.06 |      0.0009 |        0.3078 |
| TCQR-G            |    0.1  |      0.0022 |        0.2084 |
| TCQR-G            |    0.14 |      0.0042 |        0.1846 |
| TCQR-G            |    0.2  |      0.006  |        0.1606 |
| TCQR-G            |    0.3  |      0.0092 |        0.1379 |
| Target-only recal |    0.02 |      0.0002 |        0.4555 |
| Target-only recal |    0.04 |      0.0005 |        0.3549 |
| Target-only recal |    0.06 |      0.0007 |        0.3083 |
| Target-only recal |    0.1  |      0.0015 |        0.2491 |
| Target-only recal |    0.14 |      0.0022 |        0.2222 |
| Target-only recal |    0.2  |      0.0035 |        0.1914 |
| Target-only recal |    0.3  |      0.0054 |        0.1671 |
### E6/E7 at alpha=0.10, inputs L0 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.816 |  9.401 |    18.553 |        0.11  |     0.706 |        0.704 |      0.092 |            0.586 |
| TCQR        |  0.911 | 13.482 |    16.147 |        0.044 |     0.925 |        0.842 |      0.041 |            0.897 |
| TCQR-G      |  0.916 | 14.652 |    17.465 |        0.043 |     0.933 |        0.847 |      0.045 |            0.874 |
| TCQR-P      |  0.913 | 15.105 |    17.5   |        0.044 |     0.925 |        0.846 |      0.04  |            0.898 |
| TCQR-V      |  0.917 | 13.748 |    16.038 |        0.043 |     0.931 |        0.839 |      0.045 |            0.906 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.828 (95% band 0.779-0.869); expected mean |gap| 0.046 (95% band 0.030-0.064)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.340, 1.613]  | [-0.009, 0.006]  | [-0.002, 0.008]  |
| TCQR-V minus TCQR        | [-0.610, 0.265] | [-0.003, 0.012]  | [-0.005, 0.005]  |
| TCQR-G minus TCQR        | [0.693, 2.111]  | [-0.004, 0.024]  | [-0.010, 0.010]  |
| TCQR-P minus A3 raw band | [-4.293, 0.532] | [-0.105, -0.047] | [-0.096, -0.047] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.769 |                               0.172 |                                              16   |                                       0.056 |
| TCQR        |                             0.89  |                               0.079 |                                              10   |                                       0     |
| TCQR-V      |                             0.889 |                               0.075 |                                              10.5 |                                       0     |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0089 |        0.1281 |
| CQRmix            |    0.02 |      0.0003 |        0.2808 |
| CQRmix            |    0.04 |      0.0006 |        0.2126 |
| CQRmix            |    0.06 |      0.0017 |        0.1851 |
| CQRmix            |    0.1  |      0.0024 |        0.1625 |
| CQRmix            |    0.14 |      0.004  |        0.1477 |
| CQRmix            |    0.2  |      0.0062 |        0.1329 |
| CQRmix            |    0.3  |      0.0093 |        0.1129 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0026 |        0.2977 |
| Source-only CQR   |    0.14 |      0.0061 |        0.1846 |
| Source-only CQR   |    0.2  |      0.0078 |        0.1463 |
| Source-only CQR   |    0.3  |      0.0098 |        0.1206 |
| TCQR              |    0.02 |      0.0003 |        0.3682 |
| TCQR              |    0.04 |      0.0004 |        0.2757 |
| TCQR              |    0.06 |      0.0006 |        0.2244 |
| TCQR              |    0.1  |      0.0018 |        0.1759 |
| TCQR              |    0.14 |      0.0028 |        0.1604 |
| TCQR              |    0.2  |      0.0038 |        0.1427 |
| TCQR              |    0.3  |      0.0069 |        0.1217 |
| TCQR-G            |    0.02 |      0.0001 |        0.4902 |
| TCQR-G            |    0.04 |      0.0003 |        0.3804 |
| TCQR-G            |    0.06 |      0.0008 |        0.2826 |
| TCQR-G            |    0.1  |      0.0025 |        0.1844 |
| TCQR-G            |    0.14 |      0.0039 |        0.1618 |
| TCQR-G            |    0.2  |      0.0051 |        0.142  |
| TCQR-G            |    0.3  |      0.0081 |        0.1205 |
| Target-only recal |    0.02 |      0.0001 |        0.4306 |
| Target-only recal |    0.04 |      0.0004 |        0.3309 |
| Target-only recal |    0.06 |      0.0005 |        0.2863 |
| Target-only recal |    0.1  |      0.0012 |        0.2304 |
| Target-only recal |    0.14 |      0.0016 |        0.2045 |
| Target-only recal |    0.2  |      0.0024 |        0.1749 |
| Target-only recal |    0.3  |      0.0038 |        0.1506 |
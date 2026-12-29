### E6/E7 at alpha=0.10, inputs L0 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.827 |  9.465 |    17.76  |        0.096 |     0.706 |        0.726 |      0.096 |            0.64  |
| TCQR        |  0.912 | 13.545 |    16.094 |        0.043 |     0.922 |        0.83  |      0.044 |            0.897 |
| TCQR-G      |  0.918 | 14.384 |    17.039 |        0.042 |     0.928 |        0.842 |      0.043 |            0.889 |
| TCQR-P      |  0.91  | 15.56  |    18.045 |        0.044 |     0.922 |        0.834 |      0.043 |            0.897 |
| TCQR-V      |  0.918 | 13.555 |    15.91  |        0.042 |     0.936 |        0.826 |      0.052 |            0.906 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.828 (95% band 0.779-0.869); expected mean |gap| 0.046 (95% band 0.030-0.064)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.591, 1.871]  | [-0.010, 0.011]  | [-0.002, 0.009]  |
| TCQR-V minus TCQR        | [-0.600, 0.245] | [-0.002, 0.012]  | [-0.005, 0.005]  |
| TCQR-G minus TCQR        | [0.195, 1.553]  | [-0.006, 0.024]  | [-0.010, 0.010]  |
| TCQR-P minus A3 raw band | [-2.632, 1.497] | [-0.103, -0.048] | [-0.084, -0.043] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.795 |                               0.148 |                                              13   |                                           0 |
| TCQR        |                             0.896 |                               0.077 |                                              10   |                                           0 |
| TCQR-V      |                             0.888 |                               0.073 |                                              10.5 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0083 |        0.1341 |
| CQRmix            |    0.02 |      0.0003 |        0.2821 |
| CQRmix            |    0.04 |      0.0006 |        0.2139 |
| CQRmix            |    0.06 |      0.0019 |        0.1854 |
| CQRmix            |    0.1  |      0.0023 |        0.1653 |
| CQRmix            |    0.14 |      0.0039 |        0.1502 |
| CQRmix            |    0.2  |      0.0058 |        0.1344 |
| CQRmix            |    0.3  |      0.0087 |        0.1154 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0017 |        0.3126 |
| Source-only CQR   |    0.14 |      0.0049 |        0.1889 |
| Source-only CQR   |    0.2  |      0.0068 |        0.1513 |
| Source-only CQR   |    0.3  |      0.0086 |        0.1258 |
| TCQR              |    0.02 |      0.0002 |        0.3735 |
| TCQR              |    0.04 |      0.0004 |        0.2782 |
| TCQR              |    0.06 |      0.0007 |        0.2256 |
| TCQR              |    0.1  |      0.0017 |        0.1755 |
| TCQR              |    0.14 |      0.0026 |        0.1609 |
| TCQR              |    0.2  |      0.0037 |        0.1434 |
| TCQR              |    0.3  |      0.0067 |        0.1221 |
| TCQR-G            |    0.02 |      0.0001 |        0.494  |
| TCQR-G            |    0.04 |      0.0003 |        0.3859 |
| TCQR-G            |    0.06 |      0.0009 |        0.281  |
| TCQR-G            |    0.1  |      0.0026 |        0.184  |
| TCQR-G            |    0.14 |      0.0036 |        0.1638 |
| TCQR-G            |    0.2  |      0.0053 |        0.1453 |
| TCQR-G            |    0.3  |      0.0078 |        0.1223 |
| Target-only recal |    0.02 |      0.0001 |        0.4317 |
| Target-only recal |    0.04 |      0.0005 |        0.3301 |
| Target-only recal |    0.06 |      0.0007 |        0.2854 |
| Target-only recal |    0.1  |      0.0012 |        0.2307 |
| Target-only recal |    0.14 |      0.0015 |        0.2047 |
| Target-only recal |    0.2  |      0.0024 |        0.1726 |
| Target-only recal |    0.3  |      0.0038 |        0.1481 |
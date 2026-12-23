### E6/E7 at alpha=0.10, inputs L1 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.825 | 10.407 |    23.534 |        0.101 |     0.692 |        0.713 |      0.097 |            0.697 |
| TCQR        |  0.907 | 14.824 |    22.331 |        0.045 |     0.936 |        0.824 |      0.05  |            0.896 |
| TCQR-G      |  0.918 | 16.971 |    24.057 |        0.044 |     0.95  |        0.832 |      0.042 |            0.901 |
| TCQR-P      |  0.909 | 16.551 |    23.708 |        0.044 |     0.928 |        0.828 |      0.051 |            0.896 |
| TCQR-V      |  0.913 | 14.99  |    22.553 |        0.045 |     0.933 |        0.836 |      0.05  |            0.9   |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.779-0.870); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.594, 1.881]  | [-0.014, 0.009]  | [-0.009, 0.008]  |
| TCQR-V minus TCQR        | [-0.058, 0.709] | [-0.004, 0.011]  | [-0.005, 0.005]  |
| TCQR-G minus TCQR        | [0.480, 3.239]  | [-0.017, 0.016]  | [-0.012, 0.009]  |
| TCQR-P minus A3 raw band | [-2.809, 1.896] | [-0.102, -0.043] | [-0.089, -0.048] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.779 |                               0.143 |                                              18   |                                           0 |
| TCQR        |                             0.887 |                               0.076 |                                              10   |                                           0 |
| TCQR-V      |                             0.882 |                               0.079 |                                              11.5 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0077 |        0.1386 |
| CQRmix            |    0.02 |      0.0002 |        0.3339 |
| CQRmix            |    0.04 |      0.0004 |        0.2576 |
| CQRmix            |    0.06 |      0.0017 |        0.2102 |
| CQRmix            |    0.1  |      0.0024 |        0.174  |
| CQRmix            |    0.14 |      0.0042 |        0.1578 |
| CQRmix            |    0.2  |      0.006  |        0.1393 |
| CQRmix            |    0.3  |      0.0096 |        0.12   |
| Source-only CQR   |    0.02 |      0      |        0.7137 |
| Source-only CQR   |    0.04 |      0      |        0.7137 |
| Source-only CQR   |    0.06 |      0      |        0.7137 |
| Source-only CQR   |    0.1  |      0.0014 |        0.3454 |
| Source-only CQR   |    0.14 |      0.0054 |        0.201  |
| Source-only CQR   |    0.2  |      0.0067 |        0.1578 |
| Source-only CQR   |    0.3  |      0.0083 |        0.1307 |
| TCQR              |    0.02 |      0.0001 |        0.3934 |
| TCQR              |    0.04 |      0.0003 |        0.307  |
| TCQR              |    0.06 |      0.0006 |        0.2602 |
| TCQR              |    0.1  |      0.0016 |        0.1878 |
| TCQR              |    0.14 |      0.0028 |        0.1691 |
| TCQR              |    0.2  |      0.0037 |        0.1492 |
| TCQR              |    0.3  |      0.0069 |        0.13   |
| TCQR-G            |    0.02 |      0.0001 |        0.5039 |
| TCQR-G            |    0.04 |      0.0003 |        0.38   |
| TCQR-G            |    0.06 |      0.0008 |        0.3047 |
| TCQR-G            |    0.1  |      0.0018 |        0.2091 |
| TCQR-G            |    0.14 |      0.0041 |        0.1791 |
| TCQR-G            |    0.2  |      0.0055 |        0.1528 |
| TCQR-G            |    0.3  |      0.0079 |        0.1284 |
| Target-only recal |    0.02 |      0      |        0.4323 |
| Target-only recal |    0.04 |      0.0004 |        0.3576 |
| Target-only recal |    0.06 |      0.0005 |        0.3166 |
| Target-only recal |    0.1  |      0.0011 |        0.2408 |
| Target-only recal |    0.14 |      0.0016 |        0.2123 |
| Target-only recal |    0.2  |      0.0024 |        0.1803 |
| Target-only recal |    0.3  |      0.0043 |        0.1555 |
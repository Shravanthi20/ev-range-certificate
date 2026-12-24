### E6/E7 at alpha=0.10, inputs L1 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.818 |  9.687 |    17.962 |        0.1   |     0.683 |        0.696 |      0.102 |            0.64  |
| TCQR        |  0.909 | 13.761 |    16.292 |        0.044 |     0.931 |        0.818 |      0.049 |            0.897 |
| TCQR-G      |  0.914 | 14.616 |    17.441 |        0.044 |     0.931 |        0.832 |      0.049 |            0.889 |
| TCQR-P      |  0.91  | 15.614 |    17.855 |        0.045 |     0.931 |        0.831 |      0.043 |            0.898 |
| TCQR-V      |  0.914 | 13.796 |    16.195 |        0.044 |     0.933 |        0.822 |      0.051 |            0.902 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.780-0.869); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.288, 1.362]  | [-0.010, 0.013]  | [-0.007, 0.008]  |
| TCQR-V minus TCQR        | [-0.581, 0.297] | [-0.004, 0.011]  | [-0.005, 0.006]  |
| TCQR-G minus TCQR        | [0.246, 1.676]  | [-0.006, 0.022]  | [-0.007, 0.009]  |
| TCQR-P minus A3 raw band | [-2.386, 1.452] | [-0.117, -0.048] | [-0.096, -0.046] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.79  |                               0.148 |                                              19.5 |                                           0 |
| TCQR        |                             0.892 |                               0.074 |                                              10   |                                           0 |
| TCQR-V      |                             0.881 |                               0.081 |                                              10   |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0081 |        0.1356 |
| CQRmix            |    0.02 |      0.0003 |        0.2914 |
| CQRmix            |    0.04 |      0.0006 |        0.2193 |
| CQRmix            |    0.06 |      0.0017 |        0.1911 |
| CQRmix            |    0.1  |      0.0028 |        0.1672 |
| CQRmix            |    0.14 |      0.0042 |        0.1512 |
| CQRmix            |    0.2  |      0.0061 |        0.1353 |
| CQRmix            |    0.3  |      0.0095 |        0.1172 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0015 |        0.3178 |
| Source-only CQR   |    0.14 |      0.0045 |        0.1981 |
| Source-only CQR   |    0.2  |      0.0069 |        0.1533 |
| Source-only CQR   |    0.3  |      0.0085 |        0.1288 |
| TCQR              |    0.02 |      0.0002 |        0.3848 |
| TCQR              |    0.04 |      0.0005 |        0.2882 |
| TCQR              |    0.06 |      0.0006 |        0.2305 |
| TCQR              |    0.1  |      0.0017 |        0.1809 |
| TCQR              |    0.14 |      0.0031 |        0.1624 |
| TCQR              |    0.2  |      0.0045 |        0.1422 |
| TCQR              |    0.3  |      0.007  |        0.1226 |
| TCQR-G            |    0.02 |      0.0001 |        0.5091 |
| TCQR-G            |    0.04 |      0.0004 |        0.3886 |
| TCQR-G            |    0.06 |      0.0009 |        0.2899 |
| TCQR-G            |    0.1  |      0.0024 |        0.1901 |
| TCQR-G            |    0.14 |      0.0042 |        0.1671 |
| TCQR-G            |    0.2  |      0.0054 |        0.1443 |
| TCQR-G            |    0.3  |      0.0084 |        0.1214 |
| Target-only recal |    0.02 |      0      |        0.4368 |
| Target-only recal |    0.04 |      0.0005 |        0.3353 |
| Target-only recal |    0.06 |      0.0007 |        0.2902 |
| Target-only recal |    0.1  |      0.0011 |        0.2332 |
| Target-only recal |    0.14 |      0.0019 |        0.2047 |
| Target-only recal |    0.2  |      0.0028 |        0.1738 |
| Target-only recal |    0.3  |      0.0048 |        0.1486 |
### E6/E7 at alpha=0.10, inputs L1 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.805 |  9.462 |    19.538 |        0.111 |     0.669 |        0.696 |      0.11  |            0.556 |
| TCQR        |  0.91  | 13.666 |    16.324 |        0.044 |     0.931 |        0.822 |      0.05  |            0.897 |
| TCQR-G      |  0.912 | 14.945 |    17.818 |        0.046 |     0.933 |        0.837 |      0.049 |            0.87  |
| TCQR-P      |  0.909 | 15.454 |    17.695 |        0.045 |     0.933 |        0.83  |      0.044 |            0.898 |
| TCQR-V      |  0.915 | 13.806 |    16.311 |        0.043 |     0.933 |        0.828 |      0.05  |            0.903 |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.780-0.869); expected mean |gap| 0.046 (95% band 0.030-0.065)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler         | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:-----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.685, 1.715]   | [-0.011, 0.010]  | [-0.003, 0.004]  |
| TCQR-V minus TCQR        | [-0.411, 0.300]  | [-0.007, 0.009]  | [-0.004, 0.006]  |
| TCQR-G minus TCQR        | [0.697, 2.805]   | [-0.008, 0.025]  | [-0.006, 0.017]  |
| TCQR-P minus A3 raw band | [-5.187, -0.051] | [-0.131, -0.061] | [-0.111, -0.059] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.765 |                               0.161 |                                              16.5 |                                           0 |
| TCQR        |                             0.886 |                               0.076 |                                              10   |                                           0 |
| TCQR-V      |                             0.887 |                               0.078 |                                              10   |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0096 |        0.1338 |
| CQRmix            |    0.02 |      0.0003 |        0.2934 |
| CQRmix            |    0.04 |      0.0006 |        0.2186 |
| CQRmix            |    0.06 |      0.0015 |        0.1898 |
| CQRmix            |    0.1  |      0.0028 |        0.1685 |
| CQRmix            |    0.14 |      0.0041 |        0.1514 |
| CQRmix            |    0.2  |      0.0063 |        0.1363 |
| CQRmix            |    0.3  |      0.0102 |        0.1169 |
| Source-only CQR   |    0.02 |      0      |        0.713  |
| Source-only CQR   |    0.04 |      0      |        0.713  |
| Source-only CQR   |    0.06 |      0      |        0.713  |
| Source-only CQR   |    0.1  |      0.0024 |        0.3139 |
| Source-only CQR   |    0.14 |      0.0065 |        0.1943 |
| Source-only CQR   |    0.2  |      0.0085 |        0.1503 |
| Source-only CQR   |    0.3  |      0.0101 |        0.1262 |
| TCQR              |    0.02 |      0.0002 |        0.3831 |
| TCQR              |    0.04 |      0.0005 |        0.2842 |
| TCQR              |    0.06 |      0.0007 |        0.2284 |
| TCQR              |    0.1  |      0.0015 |        0.1815 |
| TCQR              |    0.14 |      0.003  |        0.1629 |
| TCQR              |    0.2  |      0.0041 |        0.1452 |
| TCQR              |    0.3  |      0.0074 |        0.1234 |
| TCQR-G            |    0.02 |      0.0002 |        0.5095 |
| TCQR-G            |    0.04 |      0.0004 |        0.3844 |
| TCQR-G            |    0.06 |      0.0007 |        0.2893 |
| TCQR-G            |    0.1  |      0.0025 |        0.1906 |
| TCQR-G            |    0.14 |      0.0043 |        0.1686 |
| TCQR-G            |    0.2  |      0.0057 |        0.1448 |
| TCQR-G            |    0.3  |      0.0091 |        0.1226 |
| Target-only recal |    0.02 |      0      |        0.4345 |
| Target-only recal |    0.04 |      0.0005 |        0.3361 |
| Target-only recal |    0.06 |      0.0007 |        0.2911 |
| Target-only recal |    0.1  |      0.0011 |        0.2342 |
| Target-only recal |    0.14 |      0.0017 |        0.2058 |
| Target-only recal |    0.2  |      0.0026 |        0.1741 |
| Target-only recal |    0.3  |      0.0048 |        0.1499 |
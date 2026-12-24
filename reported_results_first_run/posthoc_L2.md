### E6/E7 at alpha=0.10, inputs L2 (3 seeds, macro over platforms)
|             |   picp |   mpiw |   winkler |   upper_miss |   first20 |   worst_cell |   cell_gap |   worst_platform |
|:------------|-------:|-------:|----------:|-------------:|----------:|-------------:|-----------:|-----------------:|
| A3 raw band |  0.836 | 11.651 |    24.531 |        0.098 |     0.683 |        0.701 |      0.094 |            0.766 |
| TCQR        |  0.907 | 15.814 |    23.769 |        0.046 |     0.942 |        0.8   |      0.056 |            0.89  |
| TCQR-G      |  0.919 | 18.026 |    25.693 |        0.044 |     0.947 |        0.844 |      0.047 |            0.902 |
| TCQR-P      |  0.91  | 17.724 |    25.159 |        0.045 |     0.928 |        0.819 |      0.05  |            0.897 |
| TCQR-V      |  0.915 | 15.956 |    23.7   |        0.044 |     0.942 |        0.826 |      0.054 |            0.89  |

### E10 reference if conditional coverage were exactly 0.90 (macro, 10,000 sims)
expected worst cell 0.827 (95% band 0.777-0.870); expected mean |gap| 0.046 (95% band 0.029-0.066)

### Paired block bootstrap 95% CIs (negative = first method better)
|                          | dWinkler        | d|cov-.9|        | dUpperMiss       |
|:-------------------------|:----------------|:-----------------|:-----------------|
| TCQR-P minus TCQR        | [0.864, 2.131]  | [-0.012, 0.009]  | [-0.013, 0.006]  |
| TCQR-V minus TCQR        | [-0.838, 0.471] | [-0.002, 0.013]  | [-0.007, 0.000]  |
| TCQR-G minus TCQR        | [0.835, 3.564]  | [-0.011, 0.021]  | [-0.015, 0.005]  |
| TCQR-P minus A3 raw band | [-1.650, 2.359] | [-0.085, -0.033] | [-0.080, -0.040] |

### E8 synthetic driver change (+20 % consumption from mid-stream, most-used vehicle per platform)
|             |   coverage, 50 trips after change |   upper miss, 50 trips after change |   trips until 10-trip upper miss <= 0.10 (median) |   never recovered (share of platform-seeds) |
|:------------|----------------------------------:|------------------------------------:|--------------------------------------------------:|--------------------------------------------:|
| A3 raw band |                             0.793 |                               0.144 |                                                20 |                                           0 |
| TCQR        |                             0.893 |                               0.073 |                                                10 |                                           0 |
| TCQR-V      |                             0.887 |                               0.072 |                                                10 |                                           0 |

### E9 decision trade-off (macro; start SOC 15-40 %, R = 10 %)
| method            |   alpha |   violation |   unnecessary |
|:------------------|--------:|------------:|--------------:|
| A3 raw band       |    0.1  |      0.0078 |        0.1588 |
| CQRmix            |    0.02 |      0.0003 |        0.3519 |
| CQRmix            |    0.04 |      0.0008 |        0.276  |
| CQRmix            |    0.06 |      0.0018 |        0.2235 |
| CQRmix            |    0.1  |      0.0028 |        0.1928 |
| CQRmix            |    0.14 |      0.0046 |        0.1743 |
| CQRmix            |    0.2  |      0.0062 |        0.156  |
| CQRmix            |    0.3  |      0.0096 |        0.1347 |
| Source-only CQR   |    0.02 |      0      |        0.7137 |
| Source-only CQR   |    0.04 |      0      |        0.7137 |
| Source-only CQR   |    0.06 |      0      |        0.7137 |
| Source-only CQR   |    0.1  |      0.0011 |        0.3895 |
| Source-only CQR   |    0.14 |      0.0042 |        0.2241 |
| Source-only CQR   |    0.2  |      0.0058 |        0.1782 |
| Source-only CQR   |    0.3  |      0.009  |        0.1507 |
| TCQR              |    0.02 |      0.0003 |        0.4232 |
| TCQR              |    0.04 |      0.0007 |        0.3289 |
| TCQR              |    0.06 |      0.0008 |        0.2741 |
| TCQR              |    0.1  |      0.0022 |        0.2022 |
| TCQR              |    0.14 |      0.0034 |        0.1831 |
| TCQR              |    0.2  |      0.0046 |        0.1661 |
| TCQR              |    0.3  |      0.0075 |        0.1423 |
| TCQR-G            |    0.02 |      0.0001 |        0.5229 |
| TCQR-G            |    0.04 |      0.0004 |        0.4084 |
| TCQR-G            |    0.06 |      0.001  |        0.3223 |
| TCQR-G            |    0.1  |      0.0025 |        0.2259 |
| TCQR-G            |    0.14 |      0.0042 |        0.1928 |
| TCQR-G            |    0.2  |      0.0052 |        0.1664 |
| TCQR-G            |    0.3  |      0.0087 |        0.1415 |
| Target-only recal |    0.02 |      0.0001 |        0.4593 |
| Target-only recal |    0.04 |      0.0005 |        0.3706 |
| Target-only recal |    0.06 |      0.0007 |        0.3294 |
| Target-only recal |    0.1  |      0.0015 |        0.2563 |
| Target-only recal |    0.14 |      0.0022 |        0.226  |
| Target-only recal |    0.2  |      0.0033 |        0.1952 |
| Target-only recal |    0.3  |      0.0052 |        0.1702 |
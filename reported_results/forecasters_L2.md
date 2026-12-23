### E14 TCQR on other forecaster families, inputs L2 (macro over 6 unseen platforms)
|                                         |   mae |   picp |   worst_platform |   first20 |   mpiw |   winkler |   upper_miss |   severe |
|:----------------------------------------|------:|-------:|-----------------:|----------:|-------:|----------:|-------------:|---------:|
| ('LightGBM-QR', 'TCQR')                 | 4.028 |  0.9   |            0.885 |     0.908 | 17.467 |    27.263 |        0.051 |    0.008 |
| ('LightGBM-QR', 'raw band')             | 4.028 |  0.667 |            0.514 |     0.583 |  9.344 |    34.077 |        0.199 |    0.059 |
| ('LightGBM-QR', 'source-only CQR')      | 4.028 |  0.981 |            0.954 |     0.95  | 29.733 |    36.384 |        0.014 |    0.007 |
| ('LightGBM-QR', 'target-only recal')    | 4.028 |  0.908 |            0.88  |     0.992 | 26.532 |    35.992 |        0.041 |    0.007 |
| ('NGBoost-Normal', 'TCQR')              | 3.738 |  0.9   |            0.893 |     0.933 | 16.427 |    27.138 |        0.048 |    0.016 |
| ('NGBoost-Normal', 'raw band')          | 3.738 |  0.563 |            0.386 |     0.433 |  6.26  |    37.403 |        0.258 |    0.065 |
| ('NGBoost-Normal', 'source-only CQR')   | 3.738 |  0.988 |            0.957 |     0.983 | 35.217 |    40.739 |        0.008 |    0.006 |
| ('NGBoost-Normal', 'target-only recal') | 3.738 |  0.91  |            0.885 |     0.992 | 26.53  |    36.571 |        0.041 |    0.013 |
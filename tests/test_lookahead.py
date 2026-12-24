"""Proposition 1: with j spare misses, the certificate holds after each of the next j trips, whatever their outcomes."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import certificate as K


def test_lookahead():
    n = 300
    for tau in (.05, .10, .20):
        E = np.stack([K.log_evidence(np.arange(60), t, tau) for t in range(n + 12)], 1) >= np.log(1 / K.DELTA)
        for t in range(n):
            for s in range(min(t, 45) + 1):
                ok = E[s:, t + 1]; h = int(ok.sum()) - 1
                for i in range(1, min(h, 10) + 1): assert E[s:s + i + 1, t + i].all()
                if h >= 1: assert E[s, t]

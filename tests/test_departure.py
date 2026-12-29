"""Certificate at departure (Corollary 1): every open trip counts as a miss."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import certificate as K, departure_sim as D, fleet_core as F


def holds(S, T): return K.log_evidence(np.array([S]), T, K.TAU)[0] >= np.log(1 / K.DELTA)


def test_reduced_departure_keeps_the_stricter_certificate():
    n = 0
    for T in list(range(1, 120)) + [200, 500, 1000]:
        for S in range(0, T // 8 + 2):
            h = max((j for j in range(0, 30) if holds(S + j, T + 1)), default=-1)
            for m in range(0, h): assert holds(S + m + 1, T + m + 1); n += 1    # release needs h >= m + 1
    assert n > 300


def test_open_trips_never_help():
    lim = F.limits(400)
    for T in (45, 100, 300):
        for S in range(0, int(lim[T - 1]) + 2):
            v = [lim[T + m - 1] >= S + m for m in range(40)]; assert v == sorted(v, reverse=True)


def test_longer_missed_trips():
    lim = F.limits(400); g = np.random.default_rng(5); r = np.mean([D.record(g, n=300, lim=lim) for _ in range(400)], 0); assert r[1] <= .05 and r[0] > r[1]

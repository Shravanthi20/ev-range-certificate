"""Checks that need no dataset. Run from the repository root: python -m pytest tests"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import certificate as K, earned as Q
from earned_eval import SET


def test_45_trips_without_a_miss_are_needed():
    n = 60; _, _, cert, _ = K.monitor(np.zeros(n), np.ones(n))
    assert cert.argmax() + 1 == 45


def test_one_spare_miss_cannot_break_the_certificate():
    H = Q.spare_table(300)
    for T in range(300):
        for S in range(T + 1):
            if H[S, T] >= 1:
                assert K.log_evidence(S, T + 1, K.TAU) >= Q.LOG and K.log_evidence(S + 1, T + 1, K.TAU) >= Q.LOG


def test_false_certificates_are_rare_at_the_limit():
    rng = np.random.default_rng(1); n = 500
    wrong = [K.monitor((rng.random(n) < K.TAU).astype(float), np.full(n, .5))[2].any() for _ in range(1000)]
    assert np.mean(wrong) <= K.DELTA


def test_bound_uses_only_past_trips():
    rng = np.random.default_rng(2); n = 120; u = rng.uniform(3, 15, n); y = u + rng.normal(-1, 2, n); src = rng.normal(0, 2, 200); H = Q.spare_table(n)
    a = Q.earned(u, y, src, H, **SET)[0]; y2 = y.copy(); y2[80:] += 30
    assert np.array_equal(a[:81], Q.earned(u, y2, src, H, **SET)[0][:81])

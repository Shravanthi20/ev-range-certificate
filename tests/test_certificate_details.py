"""The certificate against its equation, and its limiting cases."""
import os, sys, math
from fractions import Fraction
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pytest
import certificate as K, fleet_core as F, online_margin as M


@pytest.mark.parametrize("S,T", [(0, 0), (0, 1), (1, 1), (0, 45), (3, 120), (31, 500), (60, 60)])
@pytest.mark.parametrize("tau", [Fraction(1, 20), Fraction(1, 10), Fraction(3, 20)])
def test_evidence_is_the_equation(S, T, tau):
    """exact fractions: mean over b = 0.05, ..., 0.95 of (1 - b)^S / (1 - b tau)^T"""
    exact = sum(Fraction(1 - Fraction(i, 20)) ** S / (1 - Fraction(i, 20) * tau) ** T for i in range(1, 20)) / 19
    assert math.isclose(math.exp(K.log_evidence(S, T, float(tau))), exact, rel_tol=1e-11) and math.isclose(M.evidence(S, T, float(tau)), exact, rel_tol=1e-11)


def test_threshold_is_twenty():
    assert math.isclose(1 / K.DELTA, 20) and math.isclose(F.LOG, math.log(20))
    assert math.exp(K.log_evidence(0, 44, .10)) < 20 <= math.exp(K.log_evidence(0, 45, .10))


def test_trips_needed_without_a_miss():
    first = lambda tau: next(T for T in range(1, 200) if K.log_evidence(0, T, tau) >= F.LOG)
    assert [first(t) for t in (.05, .10, .15)] == [91, 45, 29]


def test_no_trip_gives_no_certificate():
    S, T, cert, alarm = K.monitor(np.array([]), np.array([])); assert len(cert) == len(alarm) == 0
    assert math.isclose(math.exp(K.log_evidence(0, 0, .10)), 1) and K.upper_bound([0], [0])[0] == 1


def test_first_trip():
    for miss in (0, 1): S, T, cert, _ = K.monitor(np.array([float(miss)]), np.array([.5])); assert (S[0], T[0], cert[0]) == (miss, 1, False)
    assert K.log_evidence(0, 1, .10) > 0 > K.log_evidence(1, 1, .10)


def test_consecutive_misses_end_the_certificate():
    """100 trips without a miss, then ten misses in a row: certified exactly as long as the equation, in exact fractions, gives at least 20"""
    y = np.r_[np.zeros(100), np.ones(10)]; _, _, cert, _ = K.monitor(y, np.full(110, .5)); exact = [sum(Fraction(20 - i, 20) ** k / (1 - Fraction(i, 200)) ** (100 + k) for i in range(1, 20)) / 19 >= 20 for k in range(11)]
    assert list(cert[99:]) == exact and exact[0] and not exact[-1] and exact == sorted(exact, reverse=True)


def test_limits_agree_with_the_evidence():
    for tau in (.05, .10, .15):
        lim = F.limits(400, tau); assert (np.diff(lim) >= 0).all() and lim[0] == -1
        for t in (0, 40, 45, 99, 250, 399): assert (lim[t] < 0 or K.log_evidence(lim[t], t + 1, tau) >= F.LOG) and K.log_evidence(lim[t] + 1, t + 1, tau) < F.LOG


def test_upper_bound_at_its_ends():
    assert K.upper_bound([0], [45])[0] <= .10 < K.upper_bound([0], [44])[0]                              # certified exactly when the limit reaches 0.10
    assert K.upper_bound([30], [30])[0] == 1 and K.upper_bound([0], [10 ** 6])[0] == .001                # all missed; and the first value of the grid
    U = K.upper_bound(np.arange(0, 60), np.full(60, 300)); assert (np.diff(U) >= 0).all()


def test_trips_with_the_full_range_are_not_counted():
    g = np.random.default_rng(3); y = g.uniform(0, 12, 300); hi = np.full(300, 10.); full = g.random(300) < .3; hi[full] = 100.
    a = K.monitor(y, hi); b = K.monitor(y[~full], hi[~full]); assert all((u[~full] == v).all() for u, v in zip(a, b)) and a[1][-1] == (~full).sum()
    assert (a[2][1:] == a[2][:-1])[full[1:]].all()                                                      # the state does not change on such a trip

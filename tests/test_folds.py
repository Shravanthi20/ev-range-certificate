"""The folds must not depend on the version of scikit-learn: groups of the same size are taken in a fixed order, and a group is never split."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from folds import GroupKFold


def test_folds_are_fixed():
    """worked out by hand: order g c a (3 trips), e d (2), h f b (1); each goes to the smallest fold"""
    g = np.repeat(list("abcdefgh"), [3, 1, 3, 2, 2, 1, 3, 1]); f = [sorted(set(g[va])) for _, va in GroupKFold(3).split(g, groups=g)]
    assert f == [["b", "e", "g"], ["c", "d"], ["a", "f", "h"]]


def test_groups_stay_together():
    r = np.random.default_rng(0); g = r.integers(0, 60, 1000); seen = np.zeros(1000, int)
    for tr, va in GroupKFold(5).split(g, groups=g): assert not set(g[tr]) & set(g[va]) and len(tr) + len(va) == 1000; seen[va] += 1
    assert (seen == 1).all()

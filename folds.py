"""Folds of whole groups (here: one car and week). Same rule as GroupKFold of scikit-learn 1.9.1, with which the forecasts of the paper were made: the largest group goes to the smallest fold.
Older versions of scikit-learn order groups of the same size in another way and give other folds and other training scores, so the rule is written out here."""
import numpy as np


class GroupKFold:
    def __init__(self, n_splits=5): self.n_splits = n_splits

    def split(self, X, y=None, groups=None):
        u, g = np.unique(np.asarray(groups), return_inverse=True); n = np.bincount(g); fill = np.zeros(self.n_splits); fold = np.zeros(len(u), int)
        if len(u) < self.n_splits: raise ValueError("fewer groups than folds")
        for i in np.argsort(n, kind="stable")[::-1]: j = int(np.argmin(fill)); fill[j] += n[i]; fold[i] = j
        for j in range(self.n_splits): yield np.flatnonzero(fold[g] != j), np.flatnonzero(fold[g] == j)

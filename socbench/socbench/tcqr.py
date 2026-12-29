"""TCQR: tail-wise online conformal calibration for any quantile forecaster (model-agnostic layer).

    layer = TCQR(alpha=0.10, m0=20, window=200, gamma=0.01)
    layer.set_source(src_lo_scores, src_hi_scores)       # out-of-fold exceedances on source platforms
    lo, hi = layer.interval(q_lo, q_hi, key)             # at the departure of trip key
    layer.update(y, key)                                 # at its arrival (free BMS label)
Without a key, the last interval is updated: only for trips that do not overlap.

Guarantee (THEORY.md, Theorem S1): for any data sequence, the long-run miss rate of each tail is within
(1 - alpha/2 + (M + 1) * gamma) / (gamma * T) of alpha/2, with at most M other trips under way at a departure.
"""
import numpy as np


def _wq(scores, weights, level):
    if level >= 1:
        return np.inf
    if level <= 0:
        return -np.inf
    o = np.argsort(scores)
    cw = np.cumsum(weights[o]) / (weights.sum() + 1.0)          # test point's unit mass at +inf
    k = np.searchsorted(cw, level)
    return np.inf if k >= len(o) else scores[o][k]


class TCQR:
    def __init__(self, alpha=0.10, m0=20.0, window=200, gamma=0.01, clip=1e3):
        self.alpha, self.m0, self.W, self.gamma, self.clip = alpha, m0, window, gamma, clip
        self.a = [alpha / 2, alpha / 2]
        self.t_lo, self.t_hi = [], []
        self._open = {}                                              # trips under way: forecast and interval

    def set_source(self, src_lo, src_hi):
        self.s_lo, self.s_hi = np.asarray(src_lo, float), np.asarray(src_hi, float)

    def _offset(self, src, tgt, a):
        tgt = np.asarray(tgt[-self.W:], float)
        sc = np.r_[src, tgt]
        w = np.r_[np.full(len(src), self.m0 / len(src)), np.ones(len(tgt))]
        return float(np.clip(_wq(sc, w, 1 - a), -self.clip, self.clip))

    def interval(self, q_lo, q_hi, key=None):
        c_lo = self._offset(self.s_lo, self.t_lo, self.a[0])
        c_hi = self._offset(self.s_hi, self.t_hi, self.a[1])
        self._open[key] = (q_lo, q_hi, q_lo - c_lo, q_hi + c_hi)
        return self._open[key][2:]

    def update(self, y, key=None):
        q_lo, q_hi, lo, hi = self._open.pop(key)
        self.a[0] += self.gamma * (self.alpha / 2 - float(y < lo))
        self.a[1] += self.gamma * (self.alpha / 2 - float(y > hi))
        self.t_lo.append(q_lo - y); self.t_hi.append(y - q_hi)

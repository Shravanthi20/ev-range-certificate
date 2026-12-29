"""Event order of a stream of trips (PROTOCOL.md, Extensions XXIV). A forecast is made at a departure; the outcome of a trip is known at its arrival.
At equal times arrivals come first. Departures are in the order of the start; ties keep the order of the list."""
import os
import numpy as np, pandas as pd
TRIP_ORDER = bool(os.environ.get("SOC_TRIP_ORDER"))            # the first version: every outcome is known at the next departure (only to reproduce the old results)


def arrivals(start, end):
    """order: trips in the order of their ends; k[i]: number of trips that have ended when trip i leaves (never trip i itself or a later one)"""
    start, end = np.asarray(start), np.asarray(end); n = len(start)
    if TRIP_ORDER: return np.arange(n), np.arange(n)
    if (start[1:] < start[:-1]).any(): raise ValueError("trips must be in the order of departure")
    if (end < start).any(): raise ValueError("a trip ends before it starts")
    order = np.argsort(end, kind="stable"); k = np.searchsorted(end[order], start, side="right"); rank = np.empty(n, int); rank[order] = np.arange(n)
    first = np.minimum.accumulate(rank[::-1])[::-1]            # a trip without duration that starts at the same time as trip i must not count before trip i has left
    return order, np.minimum(k, first)


def of(D):
    """events of a trip table with start_time and the recorded end_time"""
    return arrivals(D.start_time.to_numpy(), D.end_time.to_numpy())


def replay(order, k, depart, arrive):
    """calls arrive(j) for every trip that has ended and then depart(i), departure by departure; at the end the remaining arrivals"""
    done = 0
    for i in range(len(k)):
        for j in order[done:k[i]]: arrive(j)
        done = max(done, k[i]); depart(i)
    for j in order[done:]: arrive(j)


class Stream(np.ndarray):
    """outcomes in the order of departure that carry their events; arithmetic gives plain arrays"""
    def __new__(cls, y, order, k):
        s = np.asarray(y, float).view(cls); s.ev = (np.asarray(order), np.asarray(k)); assert len(s) == len(k); return s
    def __array_finalize__(self, o): self.ev = None
    def __array_wrap__(self, a, context=None, return_scalar=False): return np.asarray(a)[()] if np.ndim(a) == 0 else np.asarray(a)


def events(y):
    """events of an outcome array; a plain array is a stream without overlap"""
    if isinstance(y, Stream):
        if y.ev is None: raise ValueError("a part of a stream has no events")
        return y.ev
    return np.arange(len(y)), np.arange(len(y))

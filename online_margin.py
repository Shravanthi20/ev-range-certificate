"""The earned reserve margin as an event-driven object: one departure or one arrival at a time, as it would run in a back end. Upper bound only.
The state is a small dictionary that can be written to a JSON file and restored. It shares no code with fleet_core.py and must give the same bounds.
python online_margin.py   compares both programs on made-up trips of overlapping cars; with the saved records in results/, also on these"""
import bisect, json, math
import numpy as np

BETS = [i / 20 for i in range(1, 20)]; FULL = 99.999


def evidence(S, T, tau=.10):
    """K(S, T), equation (5) of the article: S misses in T counted trips"""
    return sum(math.exp(S * math.log1p(-b) - T * math.log1p(-b * tau)) for b in BETS) / len(BETS)


class EarnedMargin:
    """scores: out-of-fold errors (used - upper forecast, pp) of the training vehicles; medians: their median forecasts"""
    def __init__(self, scores, medians, tau=.10, delta=.05, low=.02, high=.08, need=4, window=200, weight=20., split_km=20.):
        self.set = dict(tau=tau, delta=delta, low=low, high=high, need=need, window=window, weight=weight, split_km=split_km)
        self.train = np.sort(np.asarray(scores, float) / np.sqrt(2 + np.maximum(np.asarray(medians, float), 0))); self.recent = []; self.count = {"all": [0, 0], "short": [0, 0], "long": [0, 0]}; self.road = {}; self._limit = [-1]

    # certificate
    def certified(self, group="all"): S, T = self.count[group]; return T > 0 and evidence(S, T, self.set["tau"]) >= 1 / self.set["delta"]

    def spare(self, group="all"):
        """h, equation (8): the most further misses with which the certificate still holds after one more trip; -1 if none"""
        S, T = self.count[group]
        while len(self._limit) <= T + 1:                                         # the largest allowed number of misses never falls with the number of trips
            j = self._limit[-1]
            while evidence(j + 1, len(self._limit), self.set["tau"]) >= 1 / self.set["delta"]: j += 1
            self._limit.append(j)
        return max(self._limit[T + 1] - S, -1)

    def under_way(self, group="all"): return sum(group in ("all", t["group"]) for t in self.road.values())
    def reduced(self): return sum(t["level"] > self.set["low"] + 1e-12 for t in self.road.values())

    # events
    def depart(self, trip, upper, median, planned_km):
        """returns the bound on the SOC use (pp) and the miss level of this trip"""
        if trip in self.road: raise ValueError(f"trip {trip!r} is already under way")
        if not all(map(math.isfinite, (upper, median, planned_km))): raise ValueError("forecast and planned distance must be numbers")
        g = "long" if planned_km > self.set["split_km"] else "short"; free = min(self.spare(k) - self.under_way(k) for k in ("all", g)); s = self.set
        level = s["low"] + (s["high"] - s["low"]) * min(max(free, 0) / s["need"], 1.); scale = math.sqrt(2 + max(median, 0)); bound = min(max(upper + scale * self._quantile(1 - level), -10.), 100.)
        self.road[trip] = dict(group=g, level=level, bound=bound, upper=upper, scale=scale); return bound, level

    def arrive(self, trip, used):
        """used: SOC use read from the battery (pp). Returns True if the trip was missed."""
        if not math.isfinite(used): raise ValueError("the SOC use must be a number")
        t = self.road.pop(trip); miss = used > t["bound"]
        if t["bound"] < FULL:                                                    # a trip whose bound is the full range is known before departure to hold; it is not counted
            for k in ("all", t["group"]): self.count[k][0] += miss; self.count[k][1] += 1
        self.recent = (self.recent + [(used - t["upper"]) / t["scale"]])[-self.set["window"]:]; return miss

    def _quantile(self, level):
        s = np.concatenate([self.train, self.recent]); w = np.concatenate([np.full(len(self.train), self.set["weight"] / len(self.train)), np.ones(len(self.recent))]); o = np.argsort(s, kind="stable"); c = np.cumsum(w[o]); return float(s[o][np.argmax(c >= (level - 1e-12) * c[-1])])

    # save and restore
    def state(self): return dict(settings=self.set, train=self.train.tolist(), recent=list(self.recent), count={k: [int(i) for i in v] for k, v in self.count.items()}, road=[[k, v] for k, v in self.road.items()])

    @classmethod
    def restore(cls, d):
        m = cls([0.], [0.], **d["settings"]); m.train = np.array(d["train"]); m.recent = list(d["recent"]); m.count = {k: list(v) for k, v in d["count"].items()}; m.road = {(tuple(k) if isinstance(k, list) else k): dict(v) for k, v in d["road"]}; return m


def replay(m, start, end, used, upper, median, planned, check=None):
    """Runs a record. Trips are numbered by departure. Arrivals up to and including the time of a departure come first; equal times keep the order of departure."""
    n = len(start); assert all(start[i] <= start[i + 1] for i in range(n - 1)); bound, level = np.zeros(n), np.zeros(n); road = []

    def arrive(until):
        while road and (until is None or road[0][0] <= until):
            i = road.pop(0)[1]; before = m.road[i]["level"]; miss = m.arrive(i, float(used[i]))
            if check: check(m, i, before, miss)
    for i in range(n): arrive(start[i]); bound[i], level[i] = m.depart(i, float(upper[i]), float(median[i]), float(planned[i])); bisect.insort(road, (end[i], i))
    arrive(None); return bound, level


class Theorem2:
    """check for replay: once h >= r holds, it goes on to hold and the type stays certified until a trip with the full margin is missed"""
    def __init__(self): self.on = False; self.breach = self.states = 0
    def __call__(self, m, i, level, miss):
        cautious = level <= m.set["low"] + 1e-12; holds = m.certified() and m.spare() >= m.reduced()
        if cautious and miss: self.on = holds
        else: self.breach += self.on and not holds; self.states += self.on; self.on = self.on or holds


def made_up(seed, n=600, cars=12):
    g = np.random.default_rng(seed); start = np.sort(g.integers(0, 40 * n // cars, n)).astype(float); end = start + g.integers(1, 60, n); km = g.lognormal(2, 1, n); med = .3 * km; upper = 1.2 * med + 1; return start, end, np.clip(med * np.exp(g.normal(0, .15, n)), -10, 100), upper, med, km


if __name__ == "__main__":
    import os, fleet_core as F
    g = np.random.default_rng(0); sm = g.lognormal(1, 1, 400); ss = g.normal(-.3, .5, 400) * np.sqrt(2 + sm); W = 0; T = Theorem2()
    for seed in range(20):
        s, e, y, u, md, km = made_up(seed); o, k = F.ended(s, e); k = np.minimum(k, np.arange(len(s))); z = np.sort(ss / np.sqrt(2 + np.maximum(sm, 0))); st = np.sqrt(2 + np.maximum(md, 0)); T.on = False
        a = F.run(y, u, u, st, z, z, o, k, (km > 20).astype(np.int64), 2, np.zeros(len(s), np.int64), F.limits(len(s)), 0, np.zeros(3), True); b = replay(EarnedMargin(ss, sm), s, e, y, u, md, km, T); W = max(W, np.abs(a[1] - b[0]).max(), np.abs(a[2] - b[1]).max())
    print("20 made-up records of 600 trips: largest difference to fleet_core.py", W, "| states checked", T.states, "breaches of Theorem 2", T.breach)
    J = [f"results/fleet/{p}.npz" for p in ("VW_ID3", "CUPRA_Born", "Renault_Zoe", "Tesla_Model_3", "Audi_e-tron", "Smart_ED", "iMiEV_iOn")] + ["results/audi_fleets/100-01.npz", "results/leaf_fleets/100-01_2015-01.npz"]
    for f in J:
        if not os.path.exists(f): print(f, "is not here"); continue
        x = F.Rec(dict(np.load(f))); _, hi, lev = x.method(0, F.limits(len(x.y)), "Main"); T = Theorem2(); m = EarnedMargin(x.r["src_hi"], x.r["smed"]); b = replay(m, x.start, x.end, x.y, x.o[0][:, 2], x.o[0][:, 1], x.r["plan"][x.idx], T); print(f, len(x.y), "trips: largest difference", float(np.abs(b[0] - hi).max()), "| breaches", T.breach, "in", T.states, "states | state", len(json.dumps(m.state())) // 1024, "kB")

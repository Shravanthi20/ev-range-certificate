"""Reserve rule for trips that overlap (PROTOCOL.md, Extensions XVI, F1).

h  spare misses: the most further misses with which the certificate would still hold on the next trip to end; -1 if there is none
m  other trips under way at departure

The margin of a trip may be reduced only if h >= m + 1, so the certificate can absorb a miss on this trip and on every other trip under way.
Theorem. Call a trip reduced if it leaves with a level above LOW, and let r be the number of reduced trips under way. Once h >= r holds, it goes on to hold,
and the type stays certified, until a trip that left with the largest margin is missed.
Proof. A trip without a miss does not lower h; a miss lowers it by at most one. A reduced departure needs h >= m + 1 >= r + 1, so h >= r still holds
with r + 1. A reduced trip that is missed lowers h by at most one and r by exactly one. When a trip ends without a miss, h >= 0 means that the evidence is sufficient;
when a reduced trip is missed, h >= r >= 1 just before it. Only a miss on a trip with the largest margin can therefore break h >= r or end the certificate."""
import numpy as np
import certificate as K

LOW, HIGH, NEED = .02, .08, 4


def level(h, m=0):
    """Miss level of the upper bound. With m = 0 this is the published rule."""
    return LOW + (HIGH - LOW) * min(max(h - m, 0) / NEED, 1)


class Spare:
    """h for S misses in T counted trips"""
    def __init__(self, n, tau=K.TAU):
        self.lim = np.zeros(n + 1, int); j = -1
        for t in range(n + 1):
            while K.log_evidence(np.array([j + 1]), t + 1, tau)[0] >= np.log(1 / K.DELTA): j += 1
            self.lim[t] = j

    def h(self, S, T): return max(int(self.lim[T]) - S, -1)
    def certified(self, S, T): return T > 0 and self.lim[T - 1] >= S


def adversary(H, seed, rule, steps=700):
    """One random schedule of overlapping trips. Reduced trips are missed as often as an adversary likes. Counts breaches of the theorem and lost certificates."""
    r = np.random.default_rng(seed); cars = r.integers(2, 26); p = r.choice([.05, .5, 1.]); S = T = 0; road = []; armed = False; breach = lost = 0; was = False
    for _ in range(steps):
        if road and (len(road) >= cars or r.random() < .5):
            red = road.pop(int(r.integers(len(road))) if r.random() < .7 else int(np.argmax(road)))
            miss = T > 60 and r.random() < (p if red else r.choice([0., .03, .3], p=[.6, .35, .05])); S += miss; T += 1; now = H.certified(S, T); h = H.h(S, T); lost += was and not now
            if miss and not red: armed = False                                 # the theorem allows a loss from here on, until h >= r holds again
            elif armed and (not now or h < sum(road)): breach += 1
            if now and h >= sum(road): armed = True
            was = now
        else: road.append(rule(H.h(S, T), len(road)) > LOW)
    return breach, lost


def every_order(H, T0, events=14, cars=7, rule=level):
    """Every order of departures, arrivals and misses over a number of events, from every state after T0 counted trips in which h >= r holds,
    with at most `cars` trips under way. Returns the number of states and of breaches of the theorem. A miss on a trip with the largest margin
    ends the protection, so no path goes on after it."""
    seen = set(); breach = 0; todo = [(S, T0, r, c, 0) for S in range(H.lim[T0] + 1) for r in range(min(H.h(S, T0), cars) + 1) for c in range(cars - r + 1)]
    while todo:
        q = todo.pop()
        if q in seen: continue
        seen.add(q); S, T, r, c, n = q                                         # misses, counted trips, reduced and cautious trips under way, events so far
        if n == events: continue
        if r + c < cars: red = rule(H.h(S, T), r + c) > LOW; todo.append((S, T, r + red, c + (not red), n + 1))
        for red, k in ((1, r), (0, c)):
            for miss in ((0, 1) if red else (0,)) if k else ():
                S1, T1, r1 = S + miss, T + 1, r - red; breach += not H.certified(S1, T1) or H.h(S1, T1) < r1; todo.append((S1, T1, r1, c - (1 - red), n + 1))
    return len(seen), breach


if __name__ == "__main__":
    H = Spare(1100); old = lambda h, m: level(h); START = (45, 60, 100, 200, 500, 1000)
    for name, rule in (("rule of the article (h - m)", level), ("m ignored", old)):
        a = [adversary(H, s, rule) for s in range(300)]; e = [every_order(H, T0, rule=rule) for T0 in START]
        print(name, "| 300 random schedules, up to 25 cars: breaches", sum(q[0] for q in a), "| every order of 14 departures and arrivals, up to 7 cars, after", START, "trips: states", sum(q[0] for q in e), "breaches", sum(q[1] for q in e))

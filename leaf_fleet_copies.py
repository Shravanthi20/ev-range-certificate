"""PROTOCOL.md, Extensions XVIII (E40): search for copied cars in the trips of My Electric Avenue. python -I leaf_fleet_copies.py <EVTripData.csv>
A copy may be shifted in time, and distances or energies may be changed; so times, distances, energies and durations are compared separately."""
import sys, numpy as np, pandas as pd
t = pd.read_csv(sys.argv[1], encoding="utf-8-sig").drop_duplicates(); t.columns = ["car", "start", "stop", "m", "wh", "odo"]; t["start"] = pd.to_datetime(t.start); t["stop"] = pd.to_datetime(t.stop); t = t.sort_values(["car", "start"], kind="stable").reset_index(drop=True)
c = pd.factorize(t.car, sort=True); v = c[0]; s = t.start.to_numpy().astype("datetime64[s]").astype(np.int64); e = t.stop.to_numpy().astype("datetime64[s]").astype(np.int64); n = len(t)
def shared(x, k, name, ok=None):
    """sequences of k consecutive values of one car that also occur in another car"""
    W = np.stack([x[i:n - k + 1 + i] for i in range(k)], 1); g = v[:n - k + 1] == v[k - 1:]
    if ok is not None: g &= np.all([ok[i:n - k + 1 + i] for i in range(k)], 0)
    W, w = W[g], v[:n - k + 1][g]; u, inv = np.unique(W, axis=0, return_inverse=True); inv = inv.ravel(); first = np.full(len(u), -1); d = pd.DataFrame(dict(q=inv, w=w)).drop_duplicates(); m = d.q.value_counts(); q = m[m > 1].index; p = d[d.q.isin(q)].groupby("q").w.apply(lambda z: tuple(sorted(z)[:2])).value_counts()
    print(f"{name}: {len(W)} sequences, {len(q)} shared by two cars; most in one pair of cars: {int(p.max()) if len(p) else 0}", [(c[1][a], c[1][b], int(z)) for (a, b), z in p.head(3).items()] if len(p) else "")
gap = np.r_[0, s[1:] - e[:-1]]; dur = e - s; st = np.r_[0, np.diff(s)]
print(n, "trips,", len(c[1]), "cars"); shared(dur, 4, "4 durations (s)", dur >= 60); shared(st, 3, "3 times from start to start (s)", st >= 60); shared(gap, 3, "3 breaks (s)", gap >= 60); shared(t.m.to_numpy().astype(np.int64), 3, "3 distances (m)", t.m.to_numpy() >= 500); shared(t.wh.to_numpy().astype(np.int64), 4, "4 energies (Wh)", t.wh.to_numpy() >= 50)
k = t.assign(d=dur)[(t.m >= 500)]; print("trips with the same distance, energy and duration in two cars:", int((k.groupby(["m", "wh", "d"]).car.nunique() > 1).sum()), "of", len(k)); print("trips with the same start, stop and distance in two cars:", int((k.groupby(["start", "stop", "m"]).car.nunique() > 1).sum()))

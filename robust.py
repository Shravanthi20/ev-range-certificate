"""PROTOCOL.md, Extensions XXI, points 1 to 3: the five types that played no part in the choice of the scaling, several tests at once, and other risk limits. Uses the saved forecasts.
python robust.py --inputs=L1   ->  results/robust/{groups,holm,limits}.csv"""
import glob, os, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import fleet_core as F, fleet_eval as V
T7 = V.T7; FIVE = T7[2:]; OUT = "results/robust/"; M4 = ["OQRNN", "CQRmix", "Constant 0.02, scaled", "Main"]


def groups():
    """means over the types with the same weight, with intervals from the draws; and all trips pooled"""
    S = pd.read_csv("results/fleet/summary.csv"); S = S[S.type.isin(T7)]; S["covered"] = S["cover"]; B = pd.read_csv("results/fleet/boot.csv"); B = B[B.type.isin(T7)]; n = S.groupby("type").n.first(); O = []
    for g, ps in (("five independent", FIVE), ("two used for the scaling", T7[:2]), ("all seven", T7)):
        for m in M4:
            q = S[(S.method == m) & S.type.isin(ps)].groupby("type")[["cover", "miss", "cert", "over"]].mean()
            for c in q: O.append(dict(group=g, method=m, measure=c, mean=q[c].mean(), pooled=np.average(q[c], weights=n[q.index])) | iv(B, ps, f"{c}|{m}"))
        real = B[B.draw < 0].set_index("type").loc[ps]
        for c, t in (("gain", "gain at equal reserve"), ("saved", "reserve saved at equal certified trips"), ("more_same_miss", "extra reserve at equal misses"), ("const_cert_same_reserve", "certified trips of the constant margin at equal reserve")): O.append(dict(group=g, method="Main", measure=t, mean=real[c].mean(), pooled=np.average(real[c], weights=n[ps])) | iv(B, ps, c))
        for a, b in (("cover", "OQRNN"), ("miss", "OQRNN"), ("cert", "CQRmix"), ("miss", "CQRmix"), ("over", "CQRmix")): B["d"] = B[f"{a}|Main"] - B[f"{a}|{b}"]; r = B[B.draw < 0].set_index("type").loc[ps].d; O.append(dict(group=g, method="Main", measure=f"{a}, minus {b}", mean=r.mean(), pooled=np.average(r, weights=n[ps])) | iv(B, ps, "d"))
    return pd.DataFrame(O)


def iv(B, ps, c):
    if c not in B: return dict(lo=np.nan, hi=np.nan)
    v = B[(B.draw >= 0) & B.type.isin(ps)].pivot(index="draw", columns="type", values=c).mean(axis=1, skipna=False).dropna(); assert len(v) > 990, (c, len(v)); return dict(lo=np.percentile(v, 2.5), hi=np.percentile(v, 97.5))


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); a = np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))); r = np.empty(len(p)); r[o] = np.minimum(a, 1); return r


def flips(d, g):
    """two-sided sign-flip test of a mean of zero"""
    n = len(d); s = abs(d.sum()) - 1e-12
    if n <= 20: k = ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1) * 2 - 1; return float((np.abs(k @ d) >= s).mean())
    k = (g.integers(0, 2, (100000, n)) * 2 - 1) @ d; return (1 + (np.abs(k) >= s).sum()) / 100001


def tests():
    B = pd.read_csv("results/fleet/boot.csv"); B = B[B.type.isin(T7)]; B["against CQRmix"] = B["cert|Main"] - B["cert|CQRmix"]; O = []
    for c in ("gain", "saved", "against CQRmix"):
        r = []
        for p in T7: v = B[(B.type == p) & (B.draw >= 0)][c].dropna(); r.append(dict(family=f"seven types, {c}", unit=p, value=float(B[(B.type == p) & (B.draw < 0)][c].iloc[0]), p=min(1., 2 * (1 + min((v <= 0).sum(), (v >= 0).sum())) / (len(v) + 1))))
        O += [a | dict(holm=h) for a, h in zip(r, holm([a["p"] for a in r]))]
    g = np.random.default_rng(0); r = []
    for d in ("audi_fleets", "leaf_fleets"):
        D = f"results/{d}/"; L = pd.read_csv(D + "fleets.csv").set_index("fleet"); M = pd.read_csv(D + "summary.csv"); M = M[M.method == "Main"].groupby("fleet").over.mean(); L["saved"] = 1 - M / L.need; L["unit"] = [f.split("_")[0] for f in L.index]
        for n, e in L.groupby("size"):
            u = e.groupby("unit")[["gain", "saved"]].mean()
            if len(u) >= 5: r += [dict(family="fleets", unit=f"{d} {n} cars, {len(u)} fleets, {c}", value=u[c].mean(), p=flips(u[c].to_numpy(), g)) for c in ("gain", "saved")]
    return pd.DataFrame(O + [a | dict(holm=h) for a, h in zip(r, holm([a["p"] for a in r]))])


def limit(a):
    data, path = a; x = F.Rec(dict(np.load(path))); n = len(x.y); O = []
    for tau in (.05, .10, .15):
        lim = F.limits(n, tau)
        for form, (lo, hi) in (("levels kept", (.02, .08)), ("levels in proportion", (.2 * tau, .8 * tau)), ("constant", (.2 * tau, .2 * tau))):
            for e in range(3):
                _, h, lev = x.go(e, lim, 6, 1, 1, (lo, hi, 0.)); c, first, lost, lostred, _ = F.follow(x.y, h, x.order, x.k, lev - lo + .02, lim); O.append(dict(data=data, record=os.path.basename(path)[:-4], seed=e, tau=tau, form=form, first=first or np.inf, cert=c.mean(), miss=(x.y > h).mean(), over=np.maximum(h - x.y, 0).mean(), lost=lost, lost_reduced=lostred))
    return O


if __name__ == "__main__":
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); pd.set_option("display.width", 220); G = groups(); G.to_csv(OUT + "groups.csv", index=False); print(G.round(4).to_string()); H = tests(); H.to_csv(OUT + "holm.csv", index=False); print(H.round(5).to_string())
    J = [("types", f"results/fleet/{p}.npz") for p in T7] + [(d, f) for d, k in (("audi", "results/audi_fleets/30-*.npz"), ("leaf", "results/leaf_fleets/10-*.npz")) for f in sorted(glob.glob(k)) if not f.endswith(("_rises.npz", "_slow.npz"))]
    with ProcessPoolExecutor(3) as ex: L = pd.DataFrame(sum(ex.map(limit, J), []))
    L.to_csv(OUT + "limits.csv", index=False); f = lambda d: d.groupby(["form", "tau"]).agg(runs=("first", "size"), never=("first", lambda v: int(np.isinf(v).sum())), first_min=("first", "min"), first_median=("first", "median"), first_max=("first", "max"), cert=("cert", "mean"), miss=("miss", "mean"), over=("over", "mean"), lost_reduced=("lost_reduced", "sum")).round(3).to_string()
    for d, e in L.groupby("data"): print(d, len(e.record.unique()), "records"); print(f(e))
    q = L[(L.tau == .10) & (L.form == "levels kept")]
    for d, D, k in (("types", "fleet", "type"), ("audi", "audi_fleets", "fleet"), ("leaf", "leaf_fleets", "fleet")): s = pd.read_csv(f"results/{D}/summary.csv").rename(columns={k: "record"}); s = s[s.method == "Main"]; z = q[q.data == d].merge(s, on=["record", "seed"]); assert len(z) == (q.data == d).sum(); print(d, "tau 0.10, largest difference to the saved results", max(float((z[c + "_x"] - z[c + "_y"]).abs().max()) for c in ("first", "cert", "miss", "over")))
    print(round(time.time() - t0), "s")

"""Late reports and a new bound after a change of the route (review5.py, route_change.py)."""
import importlib, json, os, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fleet_core as F, review5 as R


def record(n=700, cars=8, seed=0):
    g = np.random.default_rng(seed); start = np.sort(g.uniform(0, 200, n)); y = g.gamma(3, 2, n); m = np.clip(y + g.normal(0, 1.5, n), .3, None); s = g.normal(-1, 1.5, 300)
    r = dict(y=y, km=3 * y, plan=3 * m, veh=g.integers(0, cars, n).astype(str), start=start, end=start + g.uniform(.1, 1.5, n), src_lo=s, src_hi=s[::-1].copy(), smed=np.abs(s) + 3, **{f"o_{e}": np.c_[m - 2, m, m + 2] for e in range(3)}); return r


def late(r, report, gone, kind=0):
    n = len(r["y"]); o = r["o_0"]; order, k = F.ended(r["start"], report); k = np.minimum(k, np.arange(n)); lim = F.limits(n); st = np.sqrt(2 + np.maximum(o[:, 1], 0)); sh = np.sort(r["src_hi"] / np.sqrt(2 + np.maximum(r["smed"], 0)))
    return R.run_late(r["y"], o[:, 2], st, sh, order, k, (r["plan"] > 20).astype(np.int64), lim, kind, gone, .02), k


def test_reports_on_time_give_the_rule_of_the_article():
    for s in range(3):
        r = record(seed=s); x = F.Rec(r); z = np.zeros(700, bool)
        for m, kind in (("Main", 0), ("Constant 0.02, scaled", 1)): _, hi, lev = x.method(0, F.limits(700), m); a, b = late(r, r["end"], z, kind)[0]; assert np.abs(a - hi).max() < 1e-9 and np.abs(b - lev).max() < 1e-12


def test_a_trip_without_a_report_stays_open():
    r = record(); gone = np.zeros(700, bool); gone[5:9] = True; rep = np.where(gone, 1e9, r["end"]); (_, lev), k = late(r, rep, gone); assert (np.arange(700) - k)[50:].min() >= 4 and lev.mean() < late(r, r["end"], np.zeros(700, bool))[0][1].mean()


def test_new_plan_is_noticed_once_per_change():
    import route_change as C
    D = pd.DataFrame(dict(driven=[0, 500, 1000, 1500, 2000, 2500], left=[5000, 4500, 5600, 5200, np.nan, 7000], left_s=1., minutes=0., soc=50.)); a = C.changes(D, 5000); assert [q.driven for q in a] == [1000, 2500]
    assert C.changes(D.assign(left=5000 - D.driven), 5000) == [] and C.changes(pd.DataFrame(dict(driven=[0, 500], left=[1000, 900.])), 1000) == []          # 400 m longer: below 0.5 km


def test_remaining_route(tmp_path, monkeypatch):
    P = {1: (0, 0), 2: (1000, 0), 3: (1000, 1000), 4: (0, 1000), 5: (2000, 0)}; monkeypatch.setenv("ROAD_MAP", str(tmp_path / "map.json")); import route_plan as Q; Q = importlib.reload(Q); import route_change as C
    e = [dict(type="node", id=i, lon=x / Q.KX, lat=y / Q.KY) for i, (x, y) in P.items()] + [dict(type="way", id=10 + i, nodes=n, tags=t) for i, (n, t) in enumerate([([1, 2], dict(highway="primary", oneway="yes")), ([2, 5], dict(highway="primary")), ([1, 4, 3, 2], dict(highway="secondary"))])]
    (tmp_path / "map.json").write_text(json.dumps(dict(elements=e))); r = Q.Roads(); goal = np.array([1900., 3.]); pts = [np.array(p, float) for p in ((10, 0), (500, 0), (1000, 500), (1500, 2), (1950, 0), (500, 600))]; g = C.to_go(r, goal, pts)
    for p, z in zip(pts, g):
        d = r.route(p, goal)
        if d is None: assert np.isnan(z[1])
        else: assert z[1] == pytest.approx(d[0], abs=.01) and z[2] == pytest.approx(d[1], abs=.01)
    assert np.isnan(g[-1][1]) and g[0][1] == pytest.approx(1890, abs=.1)

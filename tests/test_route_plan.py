"""Route planner on a small made-up map: fastest and not shortest way, one-way roads, forbidden turns, snapping."""
import importlib, json, os, sys
import numpy as np, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
P = {1: (0, 0), 2: (1000, 0), 3: (1000, 1000), 4: (0, 1000), 5: (2000, 0)}


def planner(tmp_path, monkeypatch, ways, relations=()):
    monkeypatch.setenv("ROAD_MAP", str(tmp_path / "map.json")); import route_plan as Q; Q = importlib.reload(Q)
    e = [dict(type="node", id=i, lon=x / Q.KX, lat=y / Q.KY) for i, (x, y) in P.items()] + [dict(type="way", id=10 + i, nodes=n, tags=t) for i, (n, t) in enumerate(ways)] + list(relations)
    (tmp_path / "map.json").write_text(json.dumps(dict(elements=e))); return Q, Q.Roads()


def test_length_and_duration(tmp_path, monkeypatch):
    Q, r = planner(tmp_path, monkeypatch, [([1, 2, 5], dict(highway="primary"))]); d, t, a, b = r.route(np.array([100., 5.]), np.array([1900., -5.]))
    assert d == pytest.approx(1800, abs=.1) and t == pytest.approx(1800 / (65 / 3.6), abs=.1) and a == pytest.approx(5) and b == pytest.approx(5)


def test_fastest_not_shortest(tmp_path, monkeypatch):
    Q, r = planner(tmp_path, monkeypatch, [([1, 2], dict(highway="living_street")), ([1, 4, 3, 2], dict(highway="primary"))]); d = r.route(np.array([0., 0.]), np.array([1000., 0.]))[0]; assert d == pytest.approx(3000, abs=1)


def test_one_way(tmp_path, monkeypatch):
    Q, r = planner(tmp_path, monkeypatch, [([1, 2], dict(highway="primary", oneway="yes")), ([1, 4, 3, 2], dict(highway="primary"))]); a, b = np.array([10., 0.]), np.array([990., 0.])
    assert r.route(a, b)[0] == pytest.approx(980, abs=1) and r.route(b, a)[0] > 2900


def test_forbidden_turn(tmp_path, monkeypatch):
    ways = [([1, 2], dict(highway="primary")), ([2, 3], dict(highway="primary")), ([2, 5], dict(highway="primary")), ([1, 4, 3], dict(highway="tertiary"))]; ban = dict(type="relation", id=99, tags=dict(type="restriction", restriction="no_left_turn"), members=[dict(type="way", ref=10, role="from"), dict(type="node", ref=2, role="via"), dict(type="way", ref=11, role="to")])
    a, b = np.array([100., 0.]), np.array([1000., 900.]); Q, r = planner(tmp_path, monkeypatch, ways); assert r.route(a, b)[0] == pytest.approx(1800, abs=1)
    Q, r = planner(tmp_path, monkeypatch, ways, [ban]); assert r.route(a, b)[0] > 1900


def test_no_road_and_tags(tmp_path, monkeypatch):
    Q, r = planner(tmp_path, monkeypatch, [([1, 2], dict(highway="primary"))]); assert r.route(np.array([0., 500.]), np.array([1000., 0.])) is None
    assert Q.limit("25 mph") == pytest.approx(40.2336) and Q.limit("50") == 50 and Q.limit("signals") is None and Q.limit(None) is None
    assert Q.turn(180., False, True) > Q.turn(90., False, True) > Q.turn(0., False, True) and Q.turn(0., True, False) == 2.

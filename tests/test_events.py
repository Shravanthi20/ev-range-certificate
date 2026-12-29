"""The rule for trips that overlap, one event at a time, and against the program of the article."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pytest
import fleet_core as F, fleet_rule as R, online_margin as M

G = np.random.default_rng(0); SM = G.lognormal(1, 1, 400); SS = G.normal(-.3, .5, 400) * np.sqrt(2 + SM)
new = lambda **k: M.EarnedMargin(SS, SM, **k)


def batch(s, e, y, u, md, km):
    o, k = F.ended(s, e); k = np.minimum(k, np.arange(len(s))); z = np.sort(SS / np.sqrt(2 + SM)); a = F.run(y, u, u, np.sqrt(2 + np.maximum(md, 0)), z, z, o, k, (km > 20).astype(np.int64), 2, np.zeros(len(s), np.int64), F.limits(len(s)), 0, np.zeros(3), True); return a[1], a[2]


def warm(trips, m=None, km=5., prefix="w"):
    """m after a number of trips without a miss, one at a time"""
    m = m or new()
    for i in range(trips): m.depart((prefix, i), 5., 4., km); m.arrive((prefix, i), 1.)
    return m


def test_empty_record():
    m = new(); b, l = M.replay(m, *[np.array([])] * 6); assert len(b) == 0 and not m.certified() and m.spare() == -1 and m.under_way() == 0


def test_first_trip_uses_the_largest_margin():
    m = new(); b, l = m.depart(1, 5., 4., 5.); z = np.sort(SS / np.sqrt(2 + SM)); c = np.arange(1, 401) / 400
    assert l == .02 and np.isclose(b, 5 + np.sqrt(6) * z[np.argmax(c >= .98 - 1e-12)]) and m.arrive(1, 1.) is False and m.count["all"] == [0, 1]


def test_level_rule():
    want = {-1: .02, 0: .02, 1: .035, 2: .05, 3: .065, 4: .08, 9: .08}
    assert all(np.isclose(R.level(h), a) for h, a in want.items()) and all(np.isclose(R.level(h + 2, 2), a) for h, a in want.items() if h >= 0)
    m = warm(300); assert m.spare() > 5 and np.isclose(m.depart("x", 5., 4., 5.)[1], .08)


def test_from_cautious_to_reduced():
    """the first reduced trip is the first departure with a spare miss, not the first certified one"""
    m = new(); lev = []
    for i in range(120): h = m.spare(); lev.append((h, m.depart(i, 5., 4., 5.)[1], m.certified())); m.arrive(i, 1.)
    first = next(i for i, q in enumerate(lev) if q[1] > .02); assert lev[first][0] == 1 and lev[first - 1][0] == 0 and next(i for i, q in enumerate(lev) if q[2]) == 45 < first


def test_a_miss_uses_one_spare_miss():
    for reduced in (True, False):
        m = warm(300); h = m.spare(); b, l = m.depart("x", 5., 4., 5.)
        if not reduced: m.road["x"]["level"] = .02
        assert m.arrive("x", 60.) and m.certified() and h - 1 <= m.spare() <= h and m.count["all"] == [1, 301]


def test_full_margin_miss_can_end_the_certificate():
    m = warm(45); assert m.certified() and m.spare() == 0 and m.depart("x", 5., 4., 5.)[1] == .02; m.arrive("x", 60.); assert not m.certified()


def test_two_departures_at_the_same_time():
    """the second one counts the first one as under way; both can be missed and the certificate holds"""
    m = warm(120); h = m.spare(); a = m.depart("a", 5., 4., 5.)[1]; b = m.depart("b", 5., 4., 5.)[1]; assert m.under_way() == 2 and np.isclose(a, R.level(h, 0)) and np.isclose(b, R.level(h, 1)) and b < a
    m.arrive("a", 60.); m.arrive("b", 60.); assert m.certified() == (h >= 2 or m.count["all"][0] <= F.limits(200)[m.count["all"][1] - 1])


def test_arrivals_at_the_same_time_in_either_order():
    out = []
    for order in (("a", "b"), ("b", "a")):
        m = warm(200); m.depart("a", 5., 4., 5.); m.depart("b", 6., 5., 30.); [m.arrive(t, {"a": 60., "b": 2.}[t]) for t in order]; out.append((m.count, m.spare(), sorted(m.recent), m.depart("c", 5., 4., 5.)))
    assert out[0] == out[1]


def test_equal_times_give_the_same_result_every_time():
    s = np.repeat(np.arange(100.), 3); n = len(s); e = s + np.tile([1., 1., 2.], 100); g = np.random.default_rng(5); q = (g.uniform(0, 9, n), np.full(n, 5.), np.full(n, 4.), g.uniform(1, 40, n))
    a = M.replay(new(), s, e, *q); b = M.replay(new(), s, e, *q); c = batch(s, e, *q); assert (a[0] == b[0]).all() and np.abs(a[0] - c[0]).max() < 1e-9 and np.allclose(a[1], c[1])


def test_departure_while_reduced_trips_are_under_way():
    m = warm(400); h = m.spare(); lev = [m.depart(i, 5., 4., 5.)[1] for i in range(h + 3)]; assert m.reduced() == h and lev[h:] == [.02] * 3 and all(x >= y for x, y in zip(lev, lev[1:]))
    for i in reversed(range(h)): m.arrive(i, 60.); assert m.certified() and m.spare() >= m.reduced()                                              # every reduced trip is missed, last departure first


@pytest.mark.parametrize("seed", range(8))
def test_same_bounds_as_the_program_of_the_article(seed):
    q = M.made_up(seed, 400, 15); t = M.Theorem2(); a = M.replay(new(), *q, t); b = batch(*q); assert np.abs(a[0] - b[0]).max() < 1e-9 and np.allclose(a[1], b[1]) and t.breach == 0 and t.states > 100


@pytest.mark.parametrize("seed", range(4))
def test_theorem_when_all_reduced_trips_are_missed(seed):
    """arrivals in any order, up to 15 trips under way, every reduced trip missed, no cautious one"""
    g = np.random.default_rng(seed); m = warm(300); road = []; lost = 0
    for i in range(400):
        if road and (len(road) > 14 or g.random() < .5): j = road.pop(g.integers(len(road))); red = m.road[j]["level"] > .02 + 1e-12; m.arrive(j, 90. if red else 0.); lost += not (m.certified() and m.spare() >= m.reduced())
        else: m.depart(i, 5., 4., float(g.choice([5., 30.]))); road.append(i)
    assert lost == 0 and m.count["all"][0] > 5


def test_window_of_200_scores():
    """the 201st score replaces the first one"""
    m = new(window=200); m.depart("first", 5., 4., 5.); m.arrive("first", 40.); top = max(m.recent); [m.depart(i, 5., 4., 5.) and m.arrive(i, 1.) for i in range(199)]; assert len(m.recent) == 200 and max(m.recent) == top
    m.depart("x", 5., 4., 5.); m.arrive("x", 1.); assert len(m.recent) == 200 and max(m.recent) < top
    n = 260; s = np.arange(n) * 2.; y = np.full(n, 1.); y[0] = 40.; q = (y, np.full(n, 5.), np.full(n, 4.), np.full(n, 5.)); a, b = M.replay(new(), s, s + 1, *q), batch(s, s + 1, *q); assert np.abs(a[0] - b[0]).max() < 1e-9


def test_full_range_trip_does_not_enter_the_count():
    m = warm(60); c = {k: list(v) for k, v in m.count.items()}; h = m.spare(); b, _ = m.depart("x", 99., 80., 300.); assert b == 100 and m.arrive("x", 95.) is False and m.count == c and m.spare() == h


def test_extreme_soc_values():
    m = warm(60); b, _ = m.depart("low", -30., 0., 5.); assert b == -10 and m.arrive("low", -9.99) and m.count["all"] == [1, 61]
    b, _ = m.depart("equal", 5., 4., 5.); assert m.arrive("equal", b) is False                          # a use equal to the bound is no miss
    b, _ = m.depart("charge", 5., 4., 5.); assert m.arrive("charge", -10.) is False                    # energy recovered downhill
    for bad in (float("nan"), float("inf")):
        with pytest.raises(ValueError): m.depart("bad", bad, 4., 5.)
    m.depart("ok", 5., 4., 5.)
    with pytest.raises(ValueError): m.arrive("ok", float("nan"))
    with pytest.raises(ValueError): m.depart("ok", 5., 4., 5.)


def test_distance_groups_do_not_mix():
    m = warm(300); assert m.count == {"all": [0, 300], "short": [0, 300], "long": [0, 0]} and m.spare("long") == -1
    assert m.depart("l", 5., 4., 21.)[1] == .02 and np.isclose(m.depart("s", 5., 4., 20.)[1], R.level(m.spare(), 1)) and (m.under_way("short"), m.under_way("long"), m.under_way()) == (1, 1, 2)        # 20 km is short
    m.arrive("l", 60.); assert m.count["long"] == [1, 1] and m.count["short"] == [0, 300] and m.count["all"] == [1, 301]


@pytest.mark.parametrize("cut", [0, 1, 57, 230, 399])
def test_save_and_restore(cut):
    """stopped before departure number cut, with trips under way, written as JSON and restored: the same bounds afterwards"""
    s, e, y, u, md, km = M.made_up(3, 400, 15); ref = M.replay(new(), s, e, y, u, md, km); m = new(); road = []; out = []
    for i in range(400):
        while road and road[0][0] <= s[i]: j = road.pop(0)[1]; m.arrive(j, y[j])
        if i == cut: m = M.EarnedMargin.restore(json.loads(json.dumps(m.state())))
        out.append(m.depart(i, u[i], md[i], km[i])); road = sorted(road + [(e[i], i)])
    assert np.array_equal(np.array(out).T, np.array(ref))

"""The online network and the capacity estimate learn from a trip only after it has ended (PROTOCOL.md, Extensions XXIV)."""
import os, sys, types
import numpy as np, pandas as pd, pytest, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import events

SRC = open(os.path.join(os.path.dirname(__file__), "..", "experiment.py"), encoding="utf8").read()


def part(name):                                                # the functions of experiment.py, without its data and its optional packages
    i = SRC.index(f"def {name}("); j = min(k for k in (SRC.find(f"\n{w}", i) for w in ("def ", "class ", "TAUS", "ONLINE_GRID", "# ---")) if k > 0); return SRC[i:j]


G = dict(np=np, torch=torch, events=events, FE=["x1", "x2"], M_CAP=.5, TAUS=torch.tensor([.05, .5, .95])); exec(part("pinball") + "\n" + part("_b3_online") + "\n" + part("online_capacity"), G)
online, capacity = G["_b3_online"], G["online_capacity"]


class Scale:
    def transform(self, x): return x.to_numpy()


def net():
    torch.manual_seed(0); n = torch.nn.Module(); n.body = torch.nn.Sequential(torch.nn.Linear(2, 4), torch.nn.ReLU(), torch.nn.Linear(4, 4), torch.nn.ReLU()); n.head = torch.nn.Linear(4, 3); n.forward = types.MethodType(lambda s, x: s.head(s.body(x)), n)
    for p in n.parameters(): p.data = p.data.abs() + .1          # all units active, so that every update changes every forecast
    return n


def trips(start, end, y=None):
    n = len(start); g = np.random.default_rng(1); t0 = pd.Timestamp("2026-01-01"); m = lambda v: t0 + pd.to_timedelta(np.asarray(v, float), unit="min")
    return pd.DataFrame(dict(x1=g.uniform(.5, 1, n), x2=g.uniform(.5, 1, n), y_e=np.linspace(5, 9, n) if y is None else y, cap_kwh=50., start_time=m(start), end_time=m(end), dsoc=np.linspace(10, 14, n), batt_energy_kwh=np.linspace(5, 9, n)))


def run(D): return online(net(), Scale(), pd.Series(dict(x1=0., x2=0.)), D, .05, 2)
def changed(D, j, column="y_e"): E = D.copy(); E.loc[j, column] *= -9.; return E      # far below every quantile: the gradient of the loss changes its sign


def test_overlap_outcome_of_open_trip_is_not_used():
    D = trips([0, 10, 40], [30, 20, 50]); a, b = run(D), run(changed(D, 0))       # A leaves first and ends after B has left
    assert (a[1] == b[1]).all() and not np.allclose(a[2], b[2])                    # B is untouched by the outcome of A; C, which leaves later, is not


def test_ended_trip_is_used_before_the_next_forecast():
    D = trips([0, 10], [5, 20]); assert not np.allclose(run(D)[1], run(changed(D, 0))[1])


def test_arrival_first_at_equal_times():
    D = trips([0, 30], [30, 40]); assert not np.allclose(run(D)[1], run(changed(D, 0))[1])
    D = trips([0, 30], [30.01, 40]); assert (run(D)[1] == run(changed(D, 0))[1]).all()


def reference(D, batches=False):
    """predict and update written out; batches: all arrivals of a departure collected first"""
    n = net(); X = torch.tensor(D[["x1", "x2"]].to_numpy(), dtype=torch.float32); y = torch.tensor(D.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(n.body[2].parameters(), lr=.05); s, e = D.start_time.to_numpy(), D.end_time.to_numpy(); out = []; todo = set(range(len(D)))
    def learn(j):
        todo.discard(j)
        for _ in range(2): opt.zero_grad(); G["pinball"](n.forward(X[j:j+1]), y[j:j+1]).backward(); opt.step()
    for i in range(len(D)):
        if batches:
            for j in sorted((j for j in todo if j < i and e[j] <= s[i]), key=lambda j: (e[j], j)): learn(j)
        else:
            while True:                                                            # one event at a time
                w = [j for j in todo if j < i and e[j] <= s[i]]
                if not w: break
                learn(min(w, key=lambda j: (e[j], j)))
        with torch.no_grad(): out.append(np.sort(n.forward(X[i:i+1]).numpy()[0]))
    return np.array(out, float) * 100 / D.cap_kwh.to_numpy()[:, None]


def test_no_overlap_gives_predict_then_update():
    D = trips(np.arange(12) * 10, np.arange(12) * 10 + 5); order, k = events.of(D); assert (k == np.arange(12)).all() and (order == np.arange(12)).all()
    n = net(); X = torch.tensor(D[["x1", "x2"]].to_numpy(), dtype=torch.float32); y = torch.tensor(D.y_e.to_numpy(), dtype=torch.float32); opt = torch.optim.SGD(n.body[2].parameters(), lr=.05); out = []
    for i in range(12):                                                            # the first version of the loop
        with torch.no_grad(): out.append(np.sort(n.forward(X[i:i+1]).numpy()[0]))
        for _ in range(2): opt.zero_grad(); G["pinball"](n.forward(X[i:i+1]), y[i:i+1]).backward(); opt.step()
    assert (run(D) == np.array(out, float) * 100 / 50.).all()


def test_batch_and_event_replay_agree():
    g = np.random.default_rng(4); s = np.sort(g.integers(0, 200, 40)); D = trips(s, s + g.integers(1, 60, 40)); a = run(D); assert (events.of(D)[1] < np.arange(40)).any()
    assert np.allclose(a, reference(D), atol=1e-6) and np.allclose(a, reference(D, True), atol=1e-6)


def test_capacity_waits_for_the_end():
    D = trips([0, 10, 40], [30, 20, 50]); a, b = capacity(D, 50.), capacity(changed(D, 0, "batt_energy_kwh"), 50.); assert a[1] == b[1] == 50. and a[2] != b[2]


def test_events_are_strict():
    with pytest.raises(ValueError): events.arrivals([2, 1], [3, 4])
    with pytest.raises(ValueError): events.arrivals([1, 2], [0, 4])
    o, k = events.arrivals([0, 0, 5], [0, 0, 6]); assert (k <= np.arange(3)).all()   # trips without duration never count before they leave
    y = events.Stream([1., 2., 3.], *events.arrivals([0, 1, 2], [5, 1.5, 3])); assert (events.events(y)[1] == [0, 0, 1]).all()
    with pytest.raises(ValueError): events.events(y[1:])
    assert type(y > 1) is np.ndarray and type(y - 1) is np.ndarray


def test_benchmark_package_reveals_labels_at_arrival():
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "socbench")); from socbench import protocol as P
    log = []
    class M:
        def fit(self, S): pass
        def predict(self, x): log.append(("departure", x.name, x.cap_kwh)); assert "dsoc" not in x.index; return 0., 5., 10.
        def update(self, x, y, e): log.append(("arrival", x.name))
    D = trips([0, 10, 30], [30, 20, 50]).assign(platform="A", duration_min=[30., 10., 20.], block="b", oat_c=20., dist_km=5., soc_start=80.); S = D.assign(platform="B")
    P.evaluate(M, pd.concat([D, S], ignore_index=True), ["x1"])
    assert [l[:2] for l in log[:6]] == [("departure", 0), ("departure", 1), ("arrival", 1), ("arrival", 0), ("departure", 2), ("arrival", 2)]
    assert log[0][2] == log[1][2] != log[4][2]                                     # the capacity estimate waits as well

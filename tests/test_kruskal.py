from pathlib import Path

import networkx as nx
from hypothesis import given, settings
from hypothesis import strategies as st

from debrissweep.dsu import DSU
from debrissweep.generator import generate
from debrissweep.kruskal import kruskal, kruskal_trace, sort_key, usable
from debrissweep.loader import load_dataset
from debrissweep.models import Corridor, Dataset, DebrisObject

ROOT = Path(__file__).resolve().parent.parent / "data"


def nx_forest_cost(ds: Dataset, extra=()) -> int:
    g = nx.Graph()
    g.add_nodes_from(ds.objects)
    for c in usable(ds.corridors, extra):
        if not g.has_edge(c.u, c.v) or g[c.u][c.v]["weight"] > c.cost:  # keep cheapest parallel edge
            g.add_edge(c.u, c.v, weight=c.cost)
    return int(nx.minimum_spanning_tree(g).size(weight="weight"))


# ---------- DSU ----------

def test_dsu_basics():
    d = DSU(range(5))
    assert d.components == 5
    assert d.union(0, 1) and d.union(3, 4)
    assert not d.union(1, 0)
    assert d.connected(0, 1) and not d.connected(1, 3)
    assert d.components == 3
    assert sorted(map(sorted, d.groups())) == [[0, 1], [2], [3, 4]]


def test_dsu_long_chain_no_recursion_error():
    d = DSU(range(100_000))
    for i in range(99_999):
        d.union(i, i + 1)
    assert d.components == 1 and d.connected(0, 99_999)


# ---------- worked example (data/sample/EXPECTED.md) ----------

def test_worked_example():
    ds = load_dataset(ROOT / "sample")
    r = kruskal(ds)
    assert [e.edge_id for e in r.edges] == [9, 7, 15, 6, 5, 4, 1, 11, 3]
    assert r.total_cost == 29 and r.root_cost == 27
    assert r.unreachable == [9, 10]
    assert [ds.name(i) for i in r.unreachable] == ["Sat-India", "Sat-Juliet"]
    assert r.reachable == set(range(9))
    assert not r.is_spanning_tree and len(r.components) == 2


def test_restricted_edges_never_used():
    ds = load_dataset(ROOT / "sample")
    r = kruskal(ds)
    assert not r.edge_ids & {14, 17, 21}


def test_tie_break_order():
    ds = load_dataset(ROOT / "sample")
    order = [c.edge_id for c in sorted(usable(ds.corridors), key=sort_key(ds))]
    # cost 4: edge 4 (sev 19) beats 1 and 11 (sev 10); 1 beats 11 on edge id
    assert order.index(4) < order.index(1) < order.index(11)
    # cost 3: edge 6 (sev 17) beats edge 5 (sev 16)
    assert order.index(6) < order.index(5)


def test_tie_break_changes_tree_not_cost():
    """Two equal-cost routes to object 2: the higher-severity one must win."""
    objs = {0: DebrisObject(0, "MC", 0, 0, 0, 0),
            1: DebrisObject(1, "low", 0, 0, 0, 1),
            2: DebrisObject(2, "high", 0, 0, 0, 9),
            3: DebrisObject(3, "target", 0, 0, 0, 5)}
    corr = [Corridor(1, 0, 1, 1), Corridor(2, 0, 2, 1),
            Corridor(3, 1, 3, 2), Corridor(4, 2, 3, 2)]
    r = kruskal(Dataset(objs, corr, []))
    assert 4 in r.edge_ids and 3 not in r.edge_ids


def test_disconnected_dataset():
    ds = load_dataset(ROOT / "disconnected")
    r = kruskal(ds)
    assert len(r.components) == 3
    assert len(r.edges) == len(ds.objects) - 3
    assert r.total_cost == nx_forest_cost(ds)


def test_only_mission_control_reachable():
    objs = {i: DebrisObject(i, f"o{i}", 0, 0, 0, 0 if i == 0 else 3) for i in range(3)}
    r = kruskal(Dataset(objs, [Corridor(1, 1, 2, 5)], []))
    assert r.reachable == {0} and r.unreachable == [1, 2] and r.total_cost == 5


def test_stress_200_matches_networkx():
    ds = load_dataset(ROOT / "stress200")
    r = kruskal(ds)
    assert r.total_cost == nx_forest_cost(ds)


# ---------- randomized (Hypothesis) ----------

@settings(max_examples=150, deadline=None)
@given(n=st.integers(2, 60), ratio=st.floats(0, 3), restricted=st.floats(0, 0.6),
       islands=st.integers(1, 4), seed=st.integers(0, 10_000))
def test_matches_networkx_on_random_graphs(n, ratio, restricted, islands, seed):
    ds = generate(n_objects=n, extra_edge_ratio=ratio, restricted_ratio=restricted,
                  islands=min(islands, n), seed=seed)
    r = kruskal(ds)
    assert r.total_cost == nx_forest_cost(ds)
    # forest property: |E| = |V| - #components, every node in exactly one component
    assert len(r.edges) == len(ds.objects) - len(r.components)
    assert sorted(x for g in r.components for x in g) == sorted(ds.objects)
    assert 0 in r.reachable


# ---------- O1: step trace for the animation ----------

def test_trace_matches_kruskal_on_sample():
    ds = load_dataset(ROOT / "sample")
    steps = kruskal_trace(ds)
    assert [s.corridor.edge_id for s in steps if s.status == "accepted"] == [e.edge_id for e in kruskal(ds).edges]
    assert {s.corridor.edge_id for s in steps if s.status == "restricted"} <= {14, 17, 21}
    assert steps[-1].cost_so_far == 29 and steps[-1].components == 2
    assert [s.components for s in steps] == sorted((s.components for s in steps), reverse=True)


@settings(max_examples=60, deadline=None)
@given(n=st.integers(2, 40), ratio=st.floats(0, 3), islands=st.integers(1, 3), seed=st.integers(0, 10_000))
def test_trace_matches_kruskal_on_random_graphs(n, ratio, islands, seed):
    ds = generate(n_objects=n, extra_edge_ratio=ratio, restricted_ratio=0.2, islands=min(islands, n), seed=seed)
    extra = [c.edge_id for c in ds.corridors[:2]]
    steps = kruskal_trace(ds, extra)
    r = kruskal(ds, extra)
    assert [s.corridor.edge_id for s in steps if s.status == "accepted"] == [e.edge_id for e in r.edges]
    assert (steps[-1].cost_so_far if steps else 0) == r.total_cost

import random
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from debrissweep.generator import generate
from debrissweep.kruskal import kruskal
from debrissweep.loader import load_dataset, load_scenario
from debrissweep.models import Corridor, Dataset, DebrisObject
from debrissweep.repair import compare, repair

ROOT = Path(__file__).resolve().parent.parent / "data"


def test_worked_example_matches_expected():
    ds = load_dataset(ROOT / "sample")
    extra = load_scenario(ROOT / "sample" / "scenario.json")
    cmp = compare(ds, extra, repeats=1)
    steps = {s.removed.edge_id: s for s in cmp.local.steps}

    assert not steps[12].was_tree_edge and steps[12].replacement is None
    assert steps[4].replacement.edge_id == 16   # tie with edge 8 broken on severity
    assert steps[3].replacement.edge_id == 10
    assert all(not s.cut_off for s in cmp.local.steps)

    assert cmp.local.forest.root_cost == 29
    assert cmp.costs_match and cmp.edges_match


def test_no_replacement_splits_tree():
    """A bridge with no alternative: the far side becomes unreachable (D9)."""
    objs = {i: DebrisObject(i, f"o{i}", 0, 0, 0, 0 if i == 0 else 5) for i in range(4)}
    corr = [Corridor(1, 0, 1, 1), Corridor(2, 1, 2, 1), Corridor(3, 2, 3, 1), Corridor(4, 0, 2, 9)]
    ds = Dataset(objs, corr, [])
    r = repair(ds, kruskal(ds), [3])
    assert r.steps[0].replacement is None
    assert r.steps[0].cut_off == [3]
    assert r.forest.unreachable == [3]
    assert r.forest.total_cost == kruskal(ds, [3]).total_cost


def test_replacement_is_never_a_blocked_edge():
    objs = {i: DebrisObject(i, f"o{i}", 0, 0, 0, 0 if i == 0 else 5) for i in range(3)}
    corr = [Corridor(1, 0, 1, 1), Corridor(2, 1, 2, 1), Corridor(3, 0, 2, 2), Corridor(4, 0, 2, 3)]
    ds = Dataset(objs, corr, [])
    r = repair(ds, kruskal(ds), [2, 3])  # edge 3 would be the cheapest replacement for 2
    assert r.steps[0].replacement.edge_id == 4


def test_unknown_edge_rejected():
    ds = load_dataset(ROOT / "sample")
    with pytest.raises(ValueError, match="unknown edge"):
        repair(ds, kruskal(ds), [999])


def test_stress_200_random_restrictions():
    ds = load_dataset(ROOT / "stress200")
    rng = random.Random(42)
    tree_ids = sorted(kruskal(ds).edge_ids)
    cmp = compare(ds, rng.sample(tree_ids, 3), repeats=3)
    assert cmp.costs_match and cmp.edges_match


@settings(max_examples=150, deadline=None)
@given(n=st.integers(2, 50), ratio=st.floats(0, 3), k=st.integers(1, 6),
       tree_only=st.booleans(), seed=st.integers(0, 10_000))
def test_local_repair_equals_full_rerun(n, ratio, k, tree_only, seed):
    ds = generate(n_objects=n, extra_edge_ratio=ratio, seed=seed)
    base = kruskal(ds)
    pool = sorted(base.edge_ids) if tree_only else [c.edge_id for c in ds.corridors]
    if not pool:
        return
    extra = random.Random(seed).sample(pool, min(k, len(pool)))
    local = repair(ds, base, extra).forest
    full = kruskal(ds, extra)
    assert local.total_cost == full.total_cost
    assert local.edge_ids == full.edge_ids  # D6 key is a strict order, so the forest is unique
    assert local.unreachable == full.unreachable

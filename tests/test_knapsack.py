import time
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from debrissweep.knapsack import brute_force, solve
from debrissweep.loader import load_dataset
from debrissweep.models import Craft, Job

ROOT = Path(__file__).resolve().parent.parent / "data"


def check_valid(plan, craft, jobs):
    by_id = {j.job_id: j for j in jobs}
    loaded = [j for js in plan.assignment.values() for j in js]
    assert len(loaded) == len(set(loaded)), "a job was used twice"
    for c in craft:
        used = sum(by_id[j].fuel_cost for j in plan.assignment[c.craft_id])
        assert used == plan.fuel_used[c.craft_id] <= c.capacity
    assert plan.total_risk == sum(by_id[j].risk for j in loaded)
    assert sorted(loaded + plan.unassigned + plan.oversized) == sorted(by_id)


def test_sample_reachable_jobs_matches_brute_force():
    ds = load_dataset(ROOT / "sample")
    jobs = [j for j in ds.jobs if j.object_id <= 8]  # Part A: objects 9, 10 unreachable
    plan = solve(ds.craft, jobs)
    check_valid(plan, ds.craft, jobs)
    assert plan.oversized == [11]
    assert plan.total_risk == brute_force(ds.craft, [j for j in jobs if j.job_id != 11])
    assert plan.unassigned  # over-demand: 65 fuel of jobs, 45 fuel of craft


def test_everything_fits():
    craft = [Craft(1, "a", 10), Craft(2, "b", 10)]
    jobs = [Job(1, 1, 5, 10), Job(2, 2, 5, 20), Job(3, 3, 10, 5)]
    plan = solve(craft, jobs)
    assert plan.total_risk == 35 and not plan.unassigned


def test_must_split_across_craft():
    """Two jobs of 6 cannot share one craft of 10: each needs its own."""
    craft = [Craft(1, "a", 10), Craft(2, "b", 10)]
    jobs = [Job(1, 1, 6, 10), Job(2, 2, 6, 10)]
    plan = solve(craft, jobs)
    assert plan.total_risk == 20
    assert plan.craft_of(1) != plan.craft_of(2)


def test_oversized_only():
    plan = solve([Craft(1, "a", 5)], [Job(1, 1, 6, 100)])
    assert plan.total_risk == 0 and plan.oversized == [1]


def test_no_jobs_and_no_craft():
    assert solve([Craft(1, "a", 5)], []).total_risk == 0
    plan = solve([], [Job(1, 1, 1, 1)])
    assert plan.total_risk == 0 and plan.oversized == [1]


def test_prefers_less_fuel_on_tie():
    plan = solve([Craft(1, "a", 10)], [Job(1, 1, 8, 10), Job(2, 2, 3, 10)])
    assert plan.total_risk == 10 and plan.fuel_used[1] == 3


def test_worst_case_size_runs_fast():
    """D2 upper limits: 3 craft x 50 fuel, 30 jobs."""
    craft = [Craft(i, f"c{i}", 50) for i in (1, 2, 3)]
    jobs = [Job(i, i, 1 + (i * 7) % 13, 10 + (i * 11) % 37) for i in range(1, 31)]
    t = time.perf_counter()
    plan = solve(craft, jobs)
    elapsed = time.perf_counter() - t
    check_valid(plan, craft, jobs)
    assert elapsed < 60, f"DP took {elapsed:.1f}s"


@settings(max_examples=200, deadline=None)
@given(caps=st.lists(st.integers(1, 15), min_size=1, max_size=3),
       jobs=st.lists(st.tuples(st.integers(1, 20), st.integers(0, 50)), max_size=7))
def test_matches_brute_force(caps, jobs):
    craft = [Craft(i, f"c{i}", c) for i, c in enumerate(caps, 1)]
    jl = [Job(i, i, w, v) for i, (w, v) in enumerate(jobs, 1)]
    plan = solve(craft, jl)
    check_valid(plan, craft, jl)
    assert plan.total_risk == brute_force(craft, jl)

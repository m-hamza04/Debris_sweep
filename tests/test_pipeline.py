from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st

from debrissweep import report
from debrissweep.cli import main
from debrissweep.generator import generate
from debrissweep.knapsack import brute_force
from debrissweep.loader import load_dataset, load_scenario
from debrissweep.pipeline import run, sensitivity, top_severity, without_objects

ROOT = Path(__file__).resolve().parent.parent / "data"
SAMPLE = ROOT / "sample"


def test_worked_example_end_to_end():
    ds = load_dataset(SAMPLE)
    r = run(ds)
    assert r.forest.total_cost == 29
    assert sorted(j.job_id for j in r.dropped_jobs) == [9, 10]
    assert r.plan.total_risk == 315
    assert r.plan.oversized == [11]
    assert r.repair is None


def test_worked_example_with_scenario():
    ds = load_dataset(SAMPLE)
    r = run(ds, load_scenario(SAMPLE / "scenario.json"))
    assert r.initial.total_cost == 29
    assert r.forest.root_cost == 29 and r.repair.edges_match
    assert r.plan.total_risk == 315  # same objects still reachable


def test_jobs_only_for_reachable_objects():
    ds = load_dataset(ROOT / "disconnected")
    r = run(ds)
    assert all(j.object_id in r.forest.reachable for j in r.reachable_jobs)
    assert all(j.object_id not in r.forest.reachable for j in r.dropped_jobs)
    loaded = {j for js in r.plan.assignment.values() for j in js}
    assert not loaded & {j.job_id for j in r.dropped_jobs}


def test_sensitivity_worked_example():
    ds = load_dataset(SAMPLE)
    s = sensitivity(ds)
    assert s.removed == [1, 2]
    assert s.variant.forest.root_cost == 24
    assert s.variant.plan.total_risk == 250
    assert s.newly_unreachable == []


def test_top_severity_ties_go_to_lower_id():
    ds = load_dataset(SAMPLE)
    ds2 = without_objects(ds, [1])  # leaves severity 9 (id 2), 8 (id 5)
    assert top_severity(ds2) == [2, 5]


def test_without_objects_drops_corridors_and_jobs():
    ds = without_objects(load_dataset(SAMPLE), [1, 2])
    assert 1 not in ds.objects and 2 not in ds.objects
    assert all(c.u not in (1, 2) and c.v not in (1, 2) for c in ds.corridors)
    assert all(j.object_id not in (1, 2) for j in ds.jobs)


def test_report_rows_render():
    ds = load_dataset(SAMPLE)
    r = run(ds, load_scenario(SAMPLE / "scenario.json"))
    for rows in (report.forest_rows(r), report.repair_rows(r), report.plan_rows(r), report.job_status_rows(r),
                 report.sensitivity_rows(sensitivity(ds))):
        assert rows and report.text_table(rows)


def test_cli_runs(capsys):
    assert main(["--data", str(SAMPLE), "--scenario", str(SAMPLE / "scenario.json"), "--sensitivity"]) == 0
    out = capsys.readouterr().out
    assert "Total risk removed: 315" in out and "Sat-India (9)" in out


def test_cli_reports_bad_data(tmp_path, capsys):
    assert main(["--data", str(tmp_path)]) == 1
    assert "file not found" in capsys.readouterr().err


@settings(max_examples=60, deadline=None)
@given(n=st.integers(2, 25), islands=st.integers(1, 3), seed=st.integers(0, 10_000))
def test_pipeline_optimal_on_random_data(n, islands, seed):
    ds = generate(n_objects=n, islands=min(islands, n), n_craft=2, capacity_range=(5, 12), n_jobs=6, seed=seed)
    r = run(ds)
    fits = [j for j in r.reachable_jobs if j.job_id not in r.plan.oversized]
    assert r.plan.total_risk == brute_force(ds.craft, fits)

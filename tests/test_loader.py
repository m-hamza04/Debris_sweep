from pathlib import Path

import pytest

from debrissweep.generator import generate
from debrissweep.loader import DataError, load_dataset, load_scenario, parse, write_dataset

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample"

GOOD = {
    "objects": "id,name,altitude_km,inclination_deg,mass_kg,severity\n"
               "0,Mission Control,0,0,0,0\n1,A,700,98,100,5\n2,B,800,70,200,7\n",
    "corridors": "edge_id,u,v,cost,restricted\n1,0,1,3,0\n2,1,2,4,1\n",
    "craft": "craft_id,name,capacity\n1,S1,10\n",
    "jobs": "job_id,object_id,fuel_cost,risk\n1,1,4,20\n",
}


def with_(**overrides):
    return {**GOOD, **overrides}


def test_loads_sample():
    ds = load_dataset(SAMPLE)
    assert len(ds.objects) == 11 and len(ds.corridors) == 21
    assert len(ds.craft) == 3 and len(ds.jobs) == 11
    assert ds.name(0) == "Mission Control"
    assert sum(c.restricted for c in ds.corridors) == 3
    assert load_scenario(SAMPLE / "scenario.json") == [4, 3, 12]


def test_parses_good_input():
    ds = parse(GOOD)
    assert ds.corridors[1].restricted is True


def test_bom_and_blank_lines_ok():
    ds = parse(with_(craft="﻿craft_id,name,capacity\n1,S1,10\n\n"))
    assert len(ds.craft) == 1


@pytest.mark.parametrize("overrides, fragment", [
    ({"objects": GOOD["objects"].replace("0,Mission Control,0,0,0,0\n", "")}, "Mission Control"),
    ({"objects": GOOD["objects"] + "2,C,1,1,1,3\n"}, "duplicate id 2"),
    ({"objects": GOOD["objects"].replace(",5\n", ",11\n")}, "severity must be 0..10"),
    ({"objects": GOOD["objects"].replace(",5\n", ",0\n")}, "severity must be 1..10"),
    ({"corridors": GOOD["corridors"] + "3,1,9,2,0\n"}, "unknown object id(s) 9"),
    ({"corridors": GOOD["corridors"] + "3,1,1,2,0\n"}, "to itself"),
    ({"corridors": GOOD["corridors"] + "3,0,2,x,0\n"}, "cost must be a whole number"),
    ({"corridors": GOOD["corridors"] + "3,0,2,2,2\n"}, "restricted must be 0..1"),
    ({"craft": "craft_id,name\n1,S1\n"}, "missing column(s) capacity"),
    ({"jobs": GOOD["jobs"] + "2,0,3,10\n"}, "Mission Control"),
    ({"jobs": GOOD["jobs"] + "2,7,3,10\n"}, "unknown object id 7"),
    ({"jobs": GOOD["jobs"] + "2,1,0,10\n"}, "fuel_cost must be >= 1"),
])
def test_rejects_bad_input(overrides, fragment):
    with pytest.raises(DataError) as e:
        parse(with_(**overrides))
    assert any(fragment in p for p in e.value.problems), e.value.problems


def test_reports_all_problems_at_once():
    bad = with_(corridors=GOOD["corridors"] + "3,1,1,2,0\n3,0,9,x,0\n")
    with pytest.raises(DataError) as e:
        parse(bad)
    assert len(e.value.problems) >= 2

def test_missing_file(tmp_path):
    with pytest.raises(DataError, match="file not found"):
        load_dataset(tmp_path)


def test_generator_round_trip(tmp_path):
    ds = generate(n_objects=50, seed=3)
    write_dataset(ds, tmp_path)
    again = load_dataset(tmp_path)
    assert again.objects == ds.objects
    assert again.corridors == ds.corridors
    assert again.jobs == ds.jobs


def test_generator_is_seeded():
    assert generate(seed=5).corridors == generate(seed=5).corridors
    assert generate(seed=5).corridors != generate(seed=6).corridors


def test_generator_islands_have_no_usable_cross_corridor():
    ds = generate(n_objects=30, islands=3, extra_edge_ratio=3, seed=1)
    import networkx as nx
    g = nx.Graph()
    g.add_nodes_from(ds.objects)
    g.add_edges_from((c.u, c.v) for c in ds.corridors if not c.restricted)
    assert nx.number_connected_components(g) == 3

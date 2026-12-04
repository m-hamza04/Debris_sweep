"""Smoke tests: sample files exist, have the agreed columns, and respect the DP limits (D2)."""
import csv
import json
from pathlib import Path

import networkx as nx

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample"

HEADERS = {
    "objects.csv": ["id", "name", "altitude_km", "inclination_deg", "mass_kg", "severity"],
    "corridors.csv": ["edge_id", "u", "v", "cost", "restricted"],
    "craft.csv": ["craft_id", "name", "capacity"],
    "jobs.csv": ["job_id", "object_id", "fuel_cost", "risk"],
}


def read(name):
    with open(SAMPLE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_headers():
    for name, expected in HEADERS.items():
        with open(SAMPLE / name, newline="", encoding="utf-8") as f:
            assert next(csv.reader(f)) == expected, name


def test_mission_control_is_id_0():  # D4
    mc = read("objects.csv")[0]
    assert (mc["id"], mc["name"], mc["severity"]) == ("0", "Mission Control", "0")


def test_dp_limits():  # D2
    craft = read("craft.csv")
    jobs = read("jobs.csv")
    assert len(craft) <= 3
    assert all(int(c["capacity"]) <= 50 for c in craft)
    assert len(jobs) <= 30


def test_expected_forest_cost_matches_networkx():
    """Cross-checks the hand-computed numbers in EXPECTED.md."""
    g = nx.Graph()
    g.add_nodes_from(int(o["id"]) for o in read("objects.csv"))
    for c in read("corridors.csv"):
        if c["restricted"] == "0":
            g.add_edge(int(c["u"]), int(c["v"]), weight=int(c["cost"]), eid=int(c["edge_id"]))
    forest = nx.minimum_spanning_tree(g)
    assert forest.size(weight="weight") == 29
    assert set(nx.node_connected_component(g, 0)) == set(range(9))

    # Repair scenario: after restricting extra edges, MC component tree costs 29.
    extra = set(json.loads((SAMPLE / "scenario.json").read_text())["extra_restricted_edges"])
    g.remove_edges_from([(u, v) for u, v, d in list(g.edges(data=True)) if d["eid"] in extra])
    mc_tree = nx.minimum_spanning_tree(g.subgraph(nx.node_connected_component(g, 0)))
    assert mc_tree.size(weight="weight") == 29

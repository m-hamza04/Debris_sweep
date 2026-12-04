"""GUI smoke tests with Streamlit's headless AppTest (no browser needed)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from debrissweep.viz import close, draw_network, layout
from debrissweep.loader import load_dataset
from debrissweep.pipeline import run

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app" / "app.py")


def metrics(at):
    return {m.label: m.value for m in at.metric}


def test_worked_example_loads():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    m = metrics(at)
    assert m["Total risk removed"] == "315"
    assert m["Unreachable objects"] == "2"
    assert m["Forest cost"] == "31"  # scenario.json restrictions are pre-selected


def test_clearing_restrictions_restores_base_forest():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.multiselect[0].set_value([]).run()
    assert not at.exception
    assert metrics(at)["Forest cost"] == "29"


@pytest.mark.parametrize("choice", ["Disconnected network", "Stress test (200 objects)"])
def test_other_datasets(choice):
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio[0].set_value(choice).run()
    assert not at.exception


def test_upload_mode_waits_for_files():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.radio[0].set_value("Upload my own CSVs").run()
    assert not at.exception
    assert any("Upload" in i.value for i in at.info)


def test_layout_is_seeded_and_complete():
    ds = load_dataset(ROOT / "data" / "sample")
    assert layout(ds) == layout(ds)
    assert set(layout(ds)) == set(ds.objects) and layout(ds)[0] == (0.0, 0.0)
    close(draw_network(run(ds, [4, 3, 12])))


def test_whatif_tab_renders_without_edits():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("No edits yet" in i.value for i in at.info)

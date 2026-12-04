"""O3: CSV export from the CLI and the shared table builder."""
import csv
import io
import zipfile
from pathlib import Path

from debrissweep import export, report
from debrissweep.loader import load_dataset
from debrissweep.pipeline import run, sensitivity

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample"


def test_tables_cover_every_result():
    ds = load_dataset(SAMPLE)
    r = run(ds, [4, 3, 12])
    t = export.tables(r, sensitivity(ds))
    assert set(t) == {"summary", "forest", "load_plan", "job_status", "repaired_forest",
                      "repair_steps", "repair_summary", "sensitivity"}
    assert set(export.tables(run(ds))) == {"summary", "forest", "load_plan", "job_status"}


def test_csv_round_trip():
    ds = load_dataset(SAMPLE)
    rows = report.job_status_rows(run(ds))
    back = list(csv.DictReader(io.StringIO(export.to_csv(rows))))
    assert [r["Status"] for r in back] == [r["Status"] for r in rows]
    assert export.to_csv([]) == ""


def test_zip_has_one_file_per_table():
    t = export.tables(run(load_dataset(SAMPLE)))
    names = zipfile.ZipFile(io.BytesIO(export.zip_bytes(t))).namelist()
    assert sorted(names) == sorted(f"{k}.csv" for k in t)

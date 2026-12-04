"""O3: export result tables as CSV files (CLI --export, GUI download buttons).

Every table is built by the same row builders the CLI and GUI print (report.py),
so an exported file always matches what is on screen.
"""
from __future__ import annotations

import csv
import io
import zipfile
from pathlib import Path

from . import report
from .pipeline import PipelineResult, Sensitivity


def tables(r: PipelineResult, sens: Sensitivity | None = None,
           methods: report.MethodComparison | None = None) -> dict[str, list[dict]]:
    """name -> rows. Empty tables (no repair, no sensitivity) are left out."""
    out = {
        "summary": [{"Measure": k, "Value": v} for k, v in report.summary(r).items()],
        "forest": report.forest_rows(r, initial=True),
        "load_plan": report.plan_rows(r),
        "job_status": report.job_status_rows(r),
    }
    if r.repair:
        out["repaired_forest"] = report.forest_rows(r)
        out["repair_steps"] = report.repair_rows(r)
        out["repair_summary"] = [{"Measure": k, "Value": v} for k, v in report.repair_summary(r).items()]
    if sens:
        out["sensitivity"] = report.sensitivity_rows(sens)
    if methods:
        out["dp_vs_greedy"] = report.method_rows(methods)
    return out


def to_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def write_all(folder: str | Path, named: dict[str, list[dict]]) -> list[Path]:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in named.items():
        path = folder / f"{name}.csv"
        # utf-8-sig so Excel shows the arrows and dashes correctly
        path.write_text(to_csv(rows), encoding="utf-8-sig", newline="")
        paths.append(path)
    return paths


def zip_bytes(named: dict[str, list[dict]]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows in named.items():
            z.writestr(f"{name}.csv", "﻿" + to_csv(rows))
    return buf.getvalue()

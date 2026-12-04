"""Load and validate the four input CSVs (M1).

Every problem in the input is collected and raised together as one DataError,
so the GUI and CLI can show the user the full list at once.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from .models import MISSION_CONTROL_ID, Corridor, Craft, Dataset, DebrisObject, Job

# D2 limits that keep the DP fast.
MAX_CRAFT = 3
MAX_CAPACITY = 50
MAX_JOBS = 30
MIN_DEBRIS, MAX_DEBRIS = 2, 200

COLUMNS = {
    "objects": ["id", "name", "altitude_km", "inclination_deg", "mass_kg", "severity"],
    "corridors": ["edge_id", "u", "v", "cost", "restricted"],
    "craft": ["craft_id", "name", "capacity"],
    "jobs": ["job_id", "object_id", "fuel_cost", "risk"],
}


class DataError(ValueError):
    """Raised with every validation problem found in the input."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Invalid input:\n  - " + "\n  - ".join(problems))


class _Rows:
    """Reads one CSV and records problems with file:line references."""

    def __init__(self, text: str, kind: str, problems: list[str]):
        self.kind, self.problems = kind, problems
        self.file = f"{kind}.csv"
        reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [c for c in COLUMNS[kind] if c not in header]
        self.rows: list[tuple[int, dict[str, str]]] = []
        if missing:
            problems.append(f"{self.file}: missing column(s) {', '.join(missing)}")
            return
        for line, row in enumerate(reader, start=2):
            row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
            if any(row.values()):
                self.rows.append((line, row))

    def err(self, line: int, msg: str) -> None:
        self.problems.append(f"{self.file} line {line}: {msg}")

    def int(self, line: int, row: dict, col: str, lo: int | None = None, hi: int | None = None):
        raw = row.get(col, "")
        try:
            value = int(raw)
        except ValueError:
            self.err(line, f"{col} must be a whole number, got {raw!r}")
            return None
        if (lo is not None and value < lo) or (hi is not None and value > hi):
            bounds = f"{lo}..{hi}" if hi is not None else f">= {lo}"
            self.err(line, f"{col} must be {bounds}, got {value}")
            return None
        return value

    def float(self, line: int, row: dict, col: str):
        raw = row.get(col, "")
        try:
            value = float(raw)
        except ValueError:
            self.err(line, f"{col} must be a number, got {raw!r}")
            return None
        if value < 0:
            self.err(line, f"{col} must be >= 0, got {value}")
            return None
        return value


def _unique(rows: _Rows, ids: list[tuple[int, int]], col: str) -> None:
    seen: dict[int, int] = {}
    for line, value in ids:
        if value in seen:
            rows.err(line, f"duplicate {col} {value} (first on line {seen[value]})")
        else:
            seen[value] = line


def parse(texts: dict[str, str], enforce_limits: bool = True) -> Dataset:
    """Build a Dataset from CSV text keyed by 'objects', 'corridors', 'craft', 'jobs'."""
    problems: list[str] = []

    # objects
    r = _Rows(texts["objects"], "objects", problems)
    objects: dict[int, DebrisObject] = {}
    ids = []
    for line, row in r.rows:
        oid = r.int(line, row, "id", lo=0)
        sev = r.int(line, row, "severity", lo=0, hi=10)
        alt, inc, mass = (r.float(line, row, c) for c in ("altitude_km", "inclination_deg", "mass_kg"))
        if not row.get("name"):
            r.err(line, "name is empty")
        if oid is None or sev is None or None in (alt, inc, mass):
            continue
        if oid != MISSION_CONTROL_ID and sev == 0:
            r.err(line, "severity must be 1..10 for debris objects")
        ids.append((line, oid))
        objects.setdefault(oid, DebrisObject(oid, row["name"], alt, inc, mass, sev))
    _unique(r, ids, "id")
    if r.rows and MISSION_CONTROL_ID not in objects:
        problems.append("objects.csv: Mission Control (id 0) is missing")
    n_debris = len([o for o in objects if o != MISSION_CONTROL_ID])
    if r.rows and not MIN_DEBRIS <= n_debris <= MAX_DEBRIS:
        problems.append(f"objects.csv: need {MIN_DEBRIS}..{MAX_DEBRIS} debris objects, got {n_debris}")

    # corridors
    r = _Rows(texts["corridors"], "corridors", problems)
    corridors: list[Corridor] = []
    ids = []
    for line, row in r.rows:
        eid = r.int(line, row, "edge_id", lo=0)
        u, v = r.int(line, row, "u", lo=0), r.int(line, row, "v", lo=0)
        cost = r.int(line, row, "cost", lo=0)
        flag = r.int(line, row, "restricted", lo=0, hi=1)
        if None in (eid, u, v, cost, flag):
            continue
        bad = [x for x in (u, v) if objects and x not in objects]
        if bad:
            r.err(line, f"unknown object id(s) {', '.join(map(str, bad))}")
            continue
        if u == v:
            r.err(line, f"corridor joins object {u} to itself")
            continue
        ids.append((line, eid))
        corridors.append(Corridor(eid, u, v, cost, bool(flag)))
    _unique(r, ids, "edge_id")

    # craft
    r = _Rows(texts["craft"], "craft", problems)
    craft: list[Craft] = []
    ids = []
    cap_hi = MAX_CAPACITY if enforce_limits else None
    for line, row in r.rows:
        cid = r.int(line, row, "craft_id", lo=0)
        cap = r.int(line, row, "capacity", lo=1, hi=cap_hi)
        if cid is None or cap is None:
            continue
        ids.append((line, cid))
        craft.append(Craft(cid, row.get("name") or f"Craft {cid}", cap))
    _unique(r, ids, "craft_id")
    if r.rows and not craft:
        problems.append("craft.csv: no valid craft")
    if enforce_limits and len(craft) > MAX_CRAFT:
        problems.append(f"craft.csv: at most {MAX_CRAFT} craft allowed (D2), got {len(craft)}")

    # jobs
    r = _Rows(texts["jobs"], "jobs", problems)
    jobs: list[Job] = []
    ids = []
    for line, row in r.rows:
        jid = r.int(line, row, "job_id", lo=0)
        oid = r.int(line, row, "object_id", lo=0)
        fuel = r.int(line, row, "fuel_cost", lo=1)
        risk = r.int(line, row, "risk", lo=0)
        if None in (jid, oid, fuel, risk):
            continue
        if objects and oid not in objects:
            r.err(line, f"unknown object id {oid}")
            continue
        if oid == MISSION_CONTROL_ID:
            r.err(line, "a job cannot target Mission Control")
            continue
        ids.append((line, jid))
        jobs.append(Job(jid, oid, fuel, risk))
    _unique(r, ids, "job_id")
    if enforce_limits and len(jobs) > MAX_JOBS:
        problems.append(f"jobs.csv: at most {MAX_JOBS} jobs allowed (D2), got {len(jobs)}")

    if problems:
        raise DataError(problems)
    return Dataset(objects, corridors, craft, jobs)


def load_dataset(folder: str | Path, enforce_limits: bool = True) -> Dataset:
    """Load objects/corridors/craft/jobs CSVs from a folder."""
    folder = Path(folder)
    texts, missing = {}, []
    for kind in COLUMNS:
        path = folder / f"{kind}.csv"
        if path.exists():
            texts[kind] = path.read_text(encoding="utf-8")
        else:
            missing.append(str(path))
    if missing:
        raise DataError([f"file not found: {m}" for m in missing])
    return parse(texts, enforce_limits)


def load_scenario(path: str | Path) -> list[int]:
    """Edge ids to restrict for the repair test (D8)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [int(e) for e in data.get("extra_restricted_edges", [])]


def write_dataset(ds: Dataset, folder: str | Path) -> None:
    """Write a Dataset back out as the four CSVs."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    tables = {
        "objects": [[o.id, o.name, o.altitude_km, o.inclination_deg, o.mass_kg, o.severity]
                    for o in sorted(ds.objects.values(), key=lambda o: o.id)],
        "corridors": [[c.edge_id, c.u, c.v, c.cost, int(c.restricted)] for c in ds.corridors],
        "craft": [[c.craft_id, c.name, c.capacity] for c in ds.craft],
        "jobs": [[j.job_id, j.object_id, j.fuel_cost, j.risk] for j in ds.jobs],
    }
    for kind, rows in tables.items():
        with open(folder / f"{kind}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(COLUMNS[kind])
            w.writerows(rows)

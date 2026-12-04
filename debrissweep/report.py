"""Turn results into rows of plain dicts, shared by the CLI and the GUI."""
from __future__ import annotations

import time
from dataclasses import dataclass

from .approx import greedy, upper_bound
from .knapsack import LoadPlan, solve
from .models import Dataset
from .pipeline import PipelineResult, Sensitivity


def label(ds: Dataset, oid: int) -> str:
    return f"{ds.name(oid)} ({oid})" if oid in ds.objects else str(oid)


def forest_rows(r: PipelineResult, initial: bool = False) -> list[dict]:
    ds = r.dataset
    f = r.initial if initial else r.forest
    return [{"Edge": e.edge_id, "From": label(ds, e.u), "To": label(ds, e.v), "Cost": e.cost,
             "Tree": "Mission Control" if e.u in f.reachable else "Isolated"} for e in f.edges]


def repair_rows(r: PipelineResult) -> list[dict]:
    if not r.repair:
        return []
    ds = r.dataset
    rows = []
    for s in r.repair.local.steps:
        rows.append({
            "Restricted edge": s.removed.edge_id,
            "Endpoints": f"{label(ds, s.removed.u)} – {label(ds, s.removed.v)}",
            "In tree?": "yes" if s.was_tree_edge else "no",
            "Replacement": (f"{s.replacement.edge_id} ({label(ds, s.replacement.u)} – "
                            f"{label(ds, s.replacement.v)}, cost {s.replacement.cost})"
                            if s.replacement else ("none — tree split" if s.was_tree_edge else "—")),
            "Cut off": ", ".join(label(ds, o) for o in s.cut_off) or "—",
        })
    return rows


def repair_summary(r: PipelineResult) -> dict | None:
    c = r.repair
    if not c:
        return None
    return {"Forest cost before": c.before.total_cost,
            "Forest cost after local repair": c.local.forest.total_cost,
            "Forest cost after full rerun": c.full.total_cost,
            "Mission Control tree after repair": c.local.forest.root_cost,
            "Same edges": c.edges_match,
            "Local repair (ms)": round(c.local_seconds * 1e3, 3),
            "Full rerun (ms)": round(c.full_seconds * 1e3, 3)}


def plan_rows(r: PipelineResult, plan: LoadPlan | None = None) -> list[dict]:
    ds, p = r.dataset, plan or r.plan
    jobs = {j.job_id: j for j in ds.jobs}
    rows = []
    for c in ds.craft:
        js = p.assignment.get(c.craft_id, [])
        rows.append({
            "Craft": c.name, "Capacity": c.capacity, "Fuel used": p.fuel_used.get(c.craft_id, 0),
            "Jobs": ", ".join(f"{j} → {label(ds, jobs[j].object_id)}" for j in js) or "—",
            "Risk removed": sum(jobs[j].risk for j in js),
        })
    return rows


def job_status_rows(r: PipelineResult, plan: LoadPlan | None = None) -> list[dict]:
    ds, p = r.dataset, plan or r.plan
    dropped = {j.job_id for j in r.dropped_jobs}
    craft_name = {c.craft_id: c.name for c in ds.craft}
    rows = []
    for j in sorted(ds.jobs, key=lambda j: j.job_id):
        cid = p.craft_of(j.job_id)
        if j.job_id in dropped:
            status = "Dropped — object unreachable"
        elif j.job_id in p.oversized:
            status = "Oversized — heavier than every craft"
        elif cid is not None:
            status = f"Loaded on {craft_name[cid]}"
        else:
            status = "Left out — not enough fuel"
        rows.append({"Job": j.job_id, "Object": label(ds, j.object_id), "Fuel": j.fuel_cost,
                     "Risk": j.risk, "Status": status})
    return rows


@dataclass
class MethodComparison:
    dp: LoadPlan | None          # None when the DP state space is too big to run
    greedy: LoadPlan
    bound: float                 # fractional upper bound on the optimum
    dp_ms: float | None
    greedy_ms: float


def compare_methods(r: PipelineResult, run_dp: bool = True) -> MethodComparison:
    """Run the exact DP and the greedy approximation on the same reachable jobs (bonus)."""
    craft, jobs = r.dataset.craft, r.reachable_jobs
    t = time.perf_counter()
    g = greedy(craft, jobs)
    g_ms = (time.perf_counter() - t) * 1e3
    dp = dp_ms = None
    if run_dp:
        t = time.perf_counter()
        dp = solve(craft, jobs)
        dp_ms = (time.perf_counter() - t) * 1e3
    return MethodComparison(dp, g, float(upper_bound(craft, jobs)), dp_ms, g_ms)


def method_rows(c: MethodComparison) -> list[dict]:
    def pct(x: int, of: float | int | None) -> str:
        return f"{100 * x / of:.1f}%" if of else "—"
    rows = []
    if c.dp is not None:
        rows.append({"Method": "Exact DP", "Risk removed": c.dp.total_risk,
                     "Jobs loaded": sum(map(len, c.dp.assignment.values())),
                     "% of optimum": "100.0%", "% of upper bound": pct(c.dp.total_risk, c.bound),
                     "Time (ms)": round(c.dp_ms, 3)})
    rows.append({"Method": "Greedy approximation", "Risk removed": c.greedy.total_risk,
                 "Jobs loaded": sum(map(len, c.greedy.assignment.values())),
                 "% of optimum": pct(c.greedy.total_risk, c.dp.total_risk if c.dp else None),
                 "% of upper bound": pct(c.greedy.total_risk, c.bound),
                 "Time (ms)": round(c.greedy_ms, 3)})
    rows.append({"Method": "Upper bound (fractional, pooled fuel)", "Risk removed": round(c.bound, 2),
                 "Jobs loaded": "—", "% of optimum": "—", "% of upper bound": "100.0%", "Time (ms)": "—"})
    return rows


def summary(r: PipelineResult) -> dict:
    return {
        "Forest cost": r.forest.total_cost,
        "Mission Control tree cost": r.forest.root_cost,
        "Reachable objects": len(r.forest.reachable) - 1,
        "Unreachable objects": len(r.forest.unreachable),
        "Jobs loaded": sum(len(v) for v in r.plan.assignment.values()),
        "Total risk removed": r.plan.total_risk,
    }


def sensitivity_rows(s: Sensitivity) -> list[dict]:
    a, b = summary(s.baseline), summary(s.variant)
    return [{"Measure": k, "Baseline": a[k], "Without top-2": b[k], "Change": b[k] - a[k]} for k in a]


def text_table(rows: list[dict]) -> str:
    if not rows:
        return "(none)"
    cols = list(rows[0])
    cells = [[str(r[c]) for c in cols] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in cells)) for i, c in enumerate(cols)]
    line = lambda vals: "  ".join(v.ljust(w) for v, w in zip(vals, widths)).rstrip()
    return "\n".join([line(cols), line(["-" * w for w in widths]), *map(line, cells)])

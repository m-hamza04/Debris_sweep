"""Command-line entry point.

    python main.py --data data/sample --scenario data/sample/scenario.json --sensitivity
    python main.py --data data/sample --method both --export output/results
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import export, report
from .loader import DataError, load_dataset, load_scenario
from .pipeline import DP_STATE_LIMIT, dp_states, run, sensitivity


def section(title: str) -> None:
    print(f"\n=== {title} ===")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="debrissweep", description="Space-debris removal planner")
    p.add_argument("--data", default="data/sample", help="folder with objects/corridors/craft/jobs CSVs")
    p.add_argument("--scenario", help="scenario.json with extra_restricted_edges for the repair test")
    p.add_argument("--restrict", type=int, nargs="*", default=[], help="extra edge ids to restrict")
    p.add_argument("--sensitivity", action="store_true", help="also rerun without the 2 highest-severity objects")
    p.add_argument("--figure", help="save the network figure to this PNG path")
    p.add_argument("--no-limits", action="store_true", help="skip the D2 size limits")
    p.add_argument("--method", choices=["dp", "greedy", "both", "auto"], default="dp",
                   help="Part B solver: exact DP, greedy approximation, both (compare), "
                        "or auto (DP unless its state space is too big)")
    p.add_argument("--export", metavar="FOLDER", help="also write every result table as CSV here")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

    try:
        ds = load_dataset(a.data, enforce_limits=not a.no_limits)
        extra = list(a.restrict) + (load_scenario(a.scenario) if a.scenario else [])
        both = a.method == "both"
        r = run(ds, extra, "auto" if both else a.method)
    except (DataError, ValueError, FileNotFoundError) as e:
        print(e, file=sys.stderr)
        return 1

    section("Part A: spanning forest" + (" (before extra restrictions)" if r.repair else ""))
    print(report.text_table(report.forest_rows(r, initial=True)))
    print(f"Total cost: {r.initial.total_cost}  (Mission Control tree: {r.initial.root_cost})")
    unreachable = [report.label(ds, o) for o in r.initial.unreachable]
    print("Unreachable from Mission Control:", ", ".join(unreachable) or "none")

    if r.repair:
        section(f"Part A: repair after restricting {extra}")
        print(report.text_table(report.repair_rows(r)))
        for k, v in report.repair_summary(r).items():
            print(f"{k}: {v}")
        print("Unreachable after repair:", ", ".join(report.label(ds, o) for o in r.forest.unreachable) or "none")

    names = {"dp": "exact DP", "greedy": "greedy approximation"}
    section(f"Part B: fleet loading ({names[r.method]})")
    print(report.text_table(report.plan_rows(r)))
    print(f"Total risk removed: {r.plan.total_risk}")
    section("Job status")
    print(report.text_table(report.job_status_rows(r)))

    methods = None
    if both:
        run_dp = dp_states(ds.craft) <= DP_STATE_LIMIT
        methods = report.compare_methods(r, run_dp=run_dp)
        section("Part B: exact DP vs greedy approximation (bonus)")
        if not run_dp:
            print(f"DP skipped: {dp_states(ds.craft):,} states is over the {DP_STATE_LIMIT:,} limit.")
        print(report.text_table(report.method_rows(methods)))

    s = None
    if a.sensitivity:
        s = sensitivity(ds, method=r.method)  # base network, no extra restrictions (D25)
        section("Sensitivity (base network): remove " + ", ".join(report.label(ds, o) for o in s.removed))
        print(report.text_table(report.sensitivity_rows(s)))
        newly = [report.label(ds, o) for o in s.newly_unreachable]
        print("Newly unreachable:", ", ".join(newly) or "none")

    if a.figure:
        from .viz import draw_network
        fig = draw_network(r)
        Path(a.figure).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(a.figure, dpi=150, bbox_inches="tight")
        print(f"\nFigure saved to {a.figure}")
    if a.export:
        paths = export.write_all(a.export, export.tables(r, s, methods))
        print(f"\nExported {len(paths)} CSV files to {a.export}: " + ", ".join(p.name for p in paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Part C: run Part A, keep only jobs on reachable objects, run Part B (M11, M12).

When extra restrictions are given, Part A's forest is repaired locally first and
Part B uses the reachability after repair (D23).

Part B runs the exact DP by default. method="greedy" uses the bonus
approximation instead, and method="auto" picks the DP only when its state
space is small enough to run in seconds (D36).
"""
from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

from .approx import greedy
from .kruskal import ForestResult, kruskal
from .knapsack import LoadPlan, solve
from .models import MISSION_CONTROL_ID, Craft, Dataset, Job
from .repair import RepairComparison, compare


@dataclass
class PipelineResult:
    dataset: Dataset
    forest: ForestResult                 # forest Part B used (repaired if restrictions given)
    initial: ForestResult                # forest before any extra restriction
    repair: RepairComparison | None
    reachable_jobs: list[Job]
    dropped_jobs: list[Job]              # jobs on unreachable objects
    plan: LoadPlan
    method: str = "dp"                   # "dp" or "greedy": what produced `plan`


METHODS = ("dp", "greedy", "auto")
DP_STATE_LIMIT = 2_000_000  # D36: about 15x the D2 worst case (51^3), still seconds per job


def dp_states(craft: list[Craft]) -> int:
    """Size of the DP state space, prod(C_j + 1)."""
    return math.prod(c.capacity + 1 for c in craft)


def pick_method(craft: list[Craft], method: str = "auto") -> str:
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}, got {method!r}")
    if method == "auto":
        return "dp" if dp_states(craft) <= DP_STATE_LIMIT else "greedy"
    return method


def load(craft: list[Craft], jobs: list[Job], method: str) -> LoadPlan:
    return solve(craft, jobs) if method == "dp" else greedy(craft, jobs)


def run(ds: Dataset, extra_restricted: Iterable[int] = (), method: str = "dp") -> PipelineResult:
    extra = list(extra_restricted)
    if extra:
        cmp = compare(ds, extra, repeats=3)
        initial, forest = cmp.before, cmp.local.forest
    else:
        cmp = None
        initial = forest = kruskal(ds)
    reachable = [j for j in ds.jobs if j.object_id in forest.reachable]
    dropped = [j for j in ds.jobs if j.object_id not in forest.reachable]
    m = pick_method(ds.craft, method)
    return PipelineResult(ds, forest, initial, cmp, reachable, dropped, load(ds.craft, reachable, m), m)


def top_severity(ds: Dataset, n: int = 2) -> list[int]:
    """The n highest-severity debris objects; ties go to the lower id (D24)."""
    debris = [o for o in ds.objects.values() if o.id != MISSION_CONTROL_ID]
    return [o.id for o in sorted(debris, key=lambda o: (-o.severity, o.id))[:n]]


def without_objects(ds: Dataset, removed: Iterable[int]) -> Dataset:
    """Copy of the dataset with these objects, their corridors and their jobs removed."""
    gone = set(removed)
    return Dataset(
        objects={i: o for i, o in ds.objects.items() if i not in gone},
        corridors=[c for c in ds.corridors if c.u not in gone and c.v not in gone],
        craft=list(ds.craft),
        jobs=[j for j in ds.jobs if j.object_id not in gone],
    )


@dataclass
class Sensitivity:
    removed: list[int]
    baseline: PipelineResult
    variant: PipelineResult

    @property
    def newly_unreachable(self) -> list[int]:
        """Objects that lose their link to Mission Control once the removed ones are gone."""
        return sorted(set(self.variant.forest.unreachable) - set(self.baseline.forest.unreachable))


def sensitivity(ds: Dataset, extra_restricted: Iterable[int] = (), n: int = 2,
                method: str = "dp") -> Sensitivity:
    """Remove the n highest-severity objects (they have been cleaned up) and rerun everything."""
    extra = list(extra_restricted)
    removed = top_severity(ds, n)
    variant_ds = without_objects(ds, removed)
    valid_ids = {c.edge_id for c in variant_ds.corridors}
    return Sensitivity(removed, run(ds, extra, method),
                       run(variant_ds, [e for e in extra if e in valid_ids], method))

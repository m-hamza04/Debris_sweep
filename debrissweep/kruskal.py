"""Part A: minimum spanning tree / forest with Kruskal + DSU (M3-M6).

Steps:
  1. Drop restricted corridors (M3).
  2. Sort the rest by (cost, -(severity u + severity v), edge_id)  (M5, D6).
  3. Add each corridor whose ends are in different DSU sets (M4).
On a disconnected graph this gives a minimum spanning forest with no special
case: Kruskal simply never finds an edge between the components.

Time: O(m log m) = O(m log n) for the sort, plus O(m * alpha(n)) for the DSU.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .dsu import DSU
from .models import MISSION_CONTROL_ID, Corridor, Dataset


@dataclass
class ForestResult:
    edges: list[Corridor]            # chosen corridors, in the order Kruskal picked them
    total_cost: int                  # cost of the whole forest
    components: list[set[int]]       # node sets, Mission Control's component first
    reachable: set[int]              # objects connected to Mission Control (incl. MC)
    unreachable: list[int]           # objects not connected to Mission Control, sorted
    order: list[Corridor] | None = None  # usable corridors in D6 order (reused by repair)

    @property
    def root_cost(self) -> int:
        """Cost of the tree that contains Mission Control."""
        return sum(e.cost for e in self.edges if e.u in self.reachable)

    @property
    def edge_ids(self) -> set[int]:
        return {e.edge_id for e in self.edges}

    @property
    def is_spanning_tree(self) -> bool:
        return len(self.components) == 1


def sort_key(ds: Dataset):
    """D6 tie-break: cheaper first, then higher combined severity, then lower edge id."""
    return lambda c: (c.cost, -(ds.severity(c.u) + ds.severity(c.v)), c.edge_id)


def usable(corridors: Iterable[Corridor], extra_restricted: Iterable[int] = ()) -> list[Corridor]:
    blocked = set(extra_restricted)
    return [c for c in corridors if not c.restricted and c.edge_id not in blocked]


def summarize(ds: Dataset, edges: list[Corridor], root: int = MISSION_CONTROL_ID) -> ForestResult:
    """Build a ForestResult from a set of forest edges (also used by repair)."""
    dsu = DSU(ds.objects)
    for e in edges:
        dsu.union(e.u, e.v)
    groups = sorted(dsu.groups(), key=lambda g: (root not in g, min(g)))
    reachable = groups[0] if root in groups[0] else set()
    unreachable = sorted(set(ds.objects) - reachable)
    return ForestResult(list(edges), sum(e.cost for e in edges), groups, reachable, unreachable)


def kruskal(ds: Dataset, extra_restricted: Iterable[int] = (), root: int = MISSION_CONTROL_ID) -> ForestResult:
    candidates = sorted(usable(ds.corridors, extra_restricted), key=sort_key(ds))
    dsu = DSU(ds.objects)
    chosen: list[Corridor] = []
    target = len(ds.objects) - 1
    for c in candidates:
        if dsu.union(c.u, c.v):
            chosen.append(c)
            if len(chosen) == target:  # spanning tree complete
                break
    result = summarize(ds, chosen, root)
    result.order = candidates
    return result


# ---------------------------------------------------------------- O1: step trace
@dataclass
class TraceStep:
    corridor: Corridor
    status: str          # "accepted", "cycle" (ends already joined) or "restricted"
    components: int      # DSU sets after this step
    cost_so_far: int     # forest cost after this step


def kruskal_trace(ds: Dataset, extra_restricted: Iterable[int] = ()) -> list[TraceStep]:
    """Kruskal one corridor at a time, for the GUI animation (O1).

    Visits every corridor in D6 order, restricted ones included (they are shown
    as skipped), and stops when the spanning tree is complete. The accepted
    corridors are exactly kruskal(ds, extra_restricted).edges, in the same order.
    This is a separate function so the timed kruskal() stays lean.
    """
    blocked = set(extra_restricted)
    dsu = DSU(ds.objects)
    steps: list[TraceStep] = []
    cost, chosen, target = 0, 0, len(ds.objects) - 1
    for c in sorted(ds.corridors, key=sort_key(ds)):
        if chosen == target:
            break
        if c.restricted or c.edge_id in blocked:
            status = "restricted"
        elif dsu.union(c.u, c.v):
            status, cost, chosen = "accepted", cost + c.cost, chosen + 1
        else:
            status = "cycle"
        steps.append(TraceStep(c, status, dsu.components, cost))
    return steps

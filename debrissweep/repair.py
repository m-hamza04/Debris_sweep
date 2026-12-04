"""Part A extension: repair the forest after more corridors are restricted (M7, D8-D10).

For each newly restricted corridor e:
  * e not in the forest  -> nothing to do (the forest is still minimum).
  * e in the forest      -> removing it splits its tree into sides S and S'.
    Add the cheapest usable corridor crossing (S, S') under the D6 order.
    If none exists the tree stays split and the cut-off objects are reported (D9).

Why this is correct (cut property): after removing e, every spanning forest of
the new graph must cross the cut (S, S') with one edge if any edge crosses it;
the cheapest such edge is safe to add, and every other forest edge is still
minimum because no cheaper path appeared. All restricted corridors are blocked
before any repair, so a replacement can never be a corridor that is about to go.

Time: O(n + m) per removed tree edge (one BFS + one scan) instead of
O(m log n) for a full Kruskal rerun.
"""
from __future__ import annotations

import time
from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass

from .kruskal import ForestResult, kruskal, sort_key, summarize, usable
from .models import MISSION_CONTROL_ID, Corridor, Dataset


@dataclass
class RepairStep:
    removed: Corridor
    was_tree_edge: bool
    replacement: Corridor | None
    cut_off: list[int]  # objects that lost their link to Mission Control in this step


@dataclass
class RepairResult:
    forest: ForestResult
    steps: list[RepairStep]


@dataclass
class RepairComparison:
    before: ForestResult
    local: RepairResult
    full: ForestResult
    local_seconds: float
    full_seconds: float

    @property
    def costs_match(self) -> bool:
        return self.local.forest.total_cost == self.full.total_cost

    @property
    def edges_match(self) -> bool:
        return self.local.forest.edge_ids == self.full.edge_ids


def _side(start: int, tree_adj: dict[int, list[Corridor]]) -> set[int]:
    seen, q = {start}, deque([start])
    while q:
        x = q.popleft()
        for c in tree_adj[x]:
            y = c.other(x)
            if y not in seen:
                seen.add(y)
                q.append(y)
    return seen


def repair(ds: Dataset, forest: ForestResult, extra_restricted: Iterable[int],
           root: int = MISSION_CONTROL_ID) -> RepairResult:
    blocked = list(dict.fromkeys(extra_restricted))  # keep order, drop repeats
    by_id = {c.edge_id: c for c in ds.corridors}
    unknown = [e for e in blocked if e not in by_id]
    if unknown:
        raise ValueError(f"unknown edge id(s): {unknown}")

    # Reuse Kruskal's sorted order when available (kept from the first run), so the
    # first crossing corridor found is the cheapest and the scan can stop there.
    # Corridors already restricted in the input are never usable; the new ones are blocked up front.
    # Blocked corridors are skipped during the scan, not filtered out first,
    # so no O(m) copy is made when the cut is crossed early in the order.
    blocked_set = set(blocked)
    if forest.order is not None:
        candidates = forest.order
    else:
        candidates = sorted(usable(ds.corridors, blocked), key=sort_key(ds))
    tree: dict[int, Corridor] = {e.edge_id: e for e in forest.edges}
    adj: dict[int, list[Corridor]] = {n: [] for n in ds.objects}
    for e in tree.values():
        adj[e.u].append(e)
        adj[e.v].append(e)

    reachable = _side(root, adj)
    steps: list[RepairStep] = []
    for eid in blocked:
        e = by_id[eid]
        if eid not in tree:
            steps.append(RepairStep(e, False, None, []))
            continue
        del tree[eid]
        adj[e.u].remove(e)
        adj[e.v].remove(e)

        # One BFS is enough: every usable corridor has both ends in e's old tree
        # (otherwise Kruskal would have joined the trees), so it crosses the cut
        # exactly when one end is in side_u.
        side_u = _side(e.u, adj)
        best = next((c for c in candidates
                     if (c.u in side_u) != (c.v in side_u)
                     and c.edge_id not in blocked_set and c.edge_id not in tree), None)
        cut_off: list[int] = []
        if best is not None:
            tree[best.edge_id] = best
            adj[best.u].append(best)
            adj[best.v].append(best)
        elif e.u in reachable:  # the side without Mission Control is lost (D9)
            lost = side_u if root not in side_u else _side(e.v, adj)
            cut_off = sorted(lost)
            reachable -= lost
        steps.append(RepairStep(e, True, best, cut_off))

    # Keep edges in a stable order: surviving original edges first, then replacements.
    original = [e for e in forest.edges if e.edge_id in tree]
    added = [s.replacement for s in steps if s.replacement and s.replacement.edge_id in tree]
    return RepairResult(summarize(ds, original + added, root), steps)


def compare(ds: Dataset, extra_restricted: Iterable[int], repeats: int = 5) -> RepairComparison:
    """Run local repair and a full Kruskal rerun on the same restrictions (D10).

    Times are the best of `repeats` runs, which filters out OS noise.
    """
    extra = list(extra_restricted)
    before = kruskal(ds)

    def best_time(fn):
        best, out = float("inf"), None
        for _ in range(repeats):
            t = time.perf_counter()
            out = fn()
            best = min(best, time.perf_counter() - t)
        return out, best

    local, t_local = best_time(lambda: repair(ds, before, extra))
    full, t_full = best_time(lambda: kruskal(ds, extra))
    return RepairComparison(before, local, full, t_local, t_full)

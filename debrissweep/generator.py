"""Seeded random dataset generator (M2, D5).

    python -m debrissweep.generator --objects 200 --seed 1 --out data/stress200
    python -m debrissweep.generator --objects 30 --islands 3 --seed 7 --out data/disconnected
"""
from __future__ import annotations

import argparse
import random

from .loader import write_dataset
from .models import MISSION_CONTROL_ID, Corridor, Craft, Dataset, DebrisObject, Job

PREFIXES = ["Sat", "RB", "Frag"]


def generate(
    n_objects: int = 20,
    extra_edge_ratio: float = 1.0,
    restricted_ratio: float = 0.1,
    islands: int = 1,
    n_craft: int = 3,
    capacity_range: tuple[int, int] = (10, 20),
    n_jobs: int | None = None,
    max_cost: int = 10,
    seed: int = 0,
) -> Dataset:
    """Random network of n_objects debris pieces plus Mission Control.

    islands > 1 splits the nodes into that many groups with no usable corridor
    between them (cross-group corridors are always restricted), so the result
    is a guaranteed disconnected network.
    extra_edge_ratio adds round(ratio * n) corridors on top of a spanning tree.
    """
    rng = random.Random(seed)
    nodes = list(range(n_objects + 1))  # 0 = Mission Control
    objects = {MISSION_CONTROL_ID: DebrisObject(0, "Mission Control", 0, 0, 0, 0)}
    for i in nodes[1:]:
        objects[i] = DebrisObject(
            i,
            f"{rng.choice(PREFIXES)}-{i:03d}",
            round(rng.uniform(400, 2000), 1),
            round(rng.uniform(0, 110), 1),
            round(rng.uniform(1, 9000), 1),
            rng.randint(1, 10),
        )

    # Assign nodes to islands; Mission Control is always in island 0.
    shuffled = nodes[1:]
    rng.shuffle(shuffled)
    group = {MISSION_CONTROL_ID: 0}
    for idx, node in enumerate(shuffled):
        group[node] = idx % islands
    members = [[n for n in nodes if group[n] == g] for g in range(islands)]

    corridors: list[Corridor] = []
    seen: set[tuple[int, int]] = set()

    def add(u: int, v: int, restricted: bool) -> None:
        key = (min(u, v), max(u, v))
        if u == v or key in seen:
            return
        seen.add(key)
        corridors.append(Corridor(len(corridors) + 1, u, v, rng.randint(1, max_cost), restricted))

    # Spanning tree inside each island keeps every island internally connected.
    for g in members:
        for i in range(1, len(g)):
            add(g[i], g[rng.randrange(i)], False)

    for _ in range(round(extra_edge_ratio * n_objects)):
        u, v = rng.sample(nodes, 2)
        cross = group[u] != group[v]
        add(u, v, cross or rng.random() < restricted_ratio)

    craft = [Craft(i, f"Sweeper-{i}", rng.randint(*capacity_range)) for i in range(1, n_craft + 1)]

    n_jobs = min(n_objects, 30) if n_jobs is None else n_jobs
    targets = rng.sample(nodes[1:], min(n_jobs, n_objects))
    jobs = [
        Job(j, oid, rng.randint(1, max(c.capacity for c in craft)), objects[oid].severity * rng.randint(5, 10))
        for j, oid in enumerate(targets, start=1)
    ]
    return Dataset(objects, corridors, craft, jobs)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--objects", type=int, default=20)
    p.add_argument("--extra-edges", type=float, default=1.0)
    p.add_argument("--restricted", type=float, default=0.1)
    p.add_argument("--islands", type=int, default=1)
    p.add_argument("--craft", type=int, default=3)
    p.add_argument("--jobs", type=int, default=None)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    ds = generate(a.objects, a.extra_edges, a.restricted, a.islands, a.craft, n_jobs=a.jobs, seed=a.seed)
    write_dataset(ds, a.out)
    print(f"Wrote {len(ds.objects) - 1} objects, {len(ds.corridors)} corridors, "
          f"{len(ds.craft)} craft, {len(ds.jobs)} jobs to {a.out}")


if __name__ == "__main__":
    main()

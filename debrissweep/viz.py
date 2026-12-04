"""Network figure (M14/M15), drawn with matplotlib only.

Layout is force-directed and seeded (D26), with Mission Control pinned at the centre.
"""
from __future__ import annotations

import math

import matplotlib
import numpy as np

matplotlib.use("Agg")  # no window needed: CLI saves PNGs, Streamlit renders figures
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from .dsu import DSU
from .kruskal import TraceStep
from .models import MISSION_CONTROL_ID, Dataset
from .pipeline import PipelineResult

TREE = "#2563eb"       # Mission Control tree
ISLAND = "#d97706"     # trees not connected to Mission Control
REPLACED = "#16a34a"   # corridors added by local repair
CUT = "#dc2626"        # restricted corridors
SPARE = "#9ca3af"      # usable corridors left out of the forest


def layout(ds: Dataset, seed: int = 0, iterations: int | None = None) -> dict[int, tuple[float, float]]:
    """Fruchterman-Reingold force-directed layout (D26), seeded so figures repeat.

    Every corridor (restricted too) pulls its ends together; every pair of
    objects pushes apart. Mission Control is pinned at the centre.
    """
    ids = sorted(ds.objects)
    n = len(ids)
    if n == 1:
        return {ids[0]: (0.0, 0.0)}
    index = {oid: i for i, oid in enumerate(ids)}
    rng = np.random.default_rng(seed)
    p = rng.uniform(-1, 1, (n, 2))
    pinned = index.get(MISSION_CONTROL_ID)
    if pinned is not None:
        p[pinned] = 0
    edges = np.array([(index[c.u], index[c.v]) for c in ds.corridors]).reshape(-1, 2)
    k = math.sqrt(4.0 / n)
    iterations = iterations or (300 if n <= 60 else 120)
    temp = 0.2
    for _ in range(iterations):
        delta = p[:, None, :] - p[None, :, :]
        dist = np.maximum(np.linalg.norm(delta, axis=-1), 1e-3)
        force = (delta / dist[..., None] * (k * k / dist)[..., None]).sum(axis=1)  # repulsion
        if len(edges):
            d = p[edges[:, 0]] - p[edges[:, 1]]
            dl = np.maximum(np.linalg.norm(d, axis=1), 1e-3)
            pull = d / dl[:, None] * (dl * dl / k)[:, None]
            np.add.at(force, edges[:, 0], -pull)
            np.add.at(force, edges[:, 1], pull)
        length = np.maximum(np.linalg.norm(force, axis=1), 1e-9)
        p += force / length[:, None] * np.minimum(length, temp)[:, None]
        if pinned is not None:
            p[pinned] = 0
        temp *= 0.985
    return {oid: (float(p[i, 0]), float(p[i, 1])) for oid, i in index.items()}


def draw_network(r: PipelineResult, labels: bool | None = None, title: str | None = None):
    ds, f = r.dataset, r.forest
    pos = layout(ds)
    labels = len(ds.objects) <= 40 if labels is None else labels
    tree_ids = f.edge_ids
    replaced = {s.replacement.edge_id for s in r.repair.local.steps if s.replacement} if r.repair else set()
    newly_cut = {s.removed.edge_id for s in r.repair.local.steps} if r.repair else set()

    fig, ax = plt.subplots(figsize=(9, 9))
    w = 1.0 if len(ds.objects) <= 60 else 0.5  # thinner lines on big graphs
    for c in ds.corridors:
        (x1, y1), (x2, y2) = pos[c.u], pos[c.v]
        if c.restricted or c.edge_id in newly_cut:
            style = dict(color=CUT, ls=":", lw=1.4 * w, alpha=0.8, zorder=1)
        elif c.edge_id in replaced:
            style = dict(color=REPLACED, lw=3 * w, zorder=3)
        elif c.edge_id in tree_ids:
            style = dict(color=TREE if c.u in f.reachable else ISLAND, lw=2.4 * w, zorder=2)
        else:
            style = dict(color=SPARE, lw=0.6 * w, alpha=0.5 if w == 1 else 0.25, zorder=0)
        ax.plot([x1, x2], [y1, y2], solid_capstyle="round", **style)
        if labels and (c.edge_id in tree_ids or c.edge_id in newly_cut):
            ax.text((x1 + x2) / 2, (y1 + y2) / 2, str(c.cost), fontsize=7, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8), zorder=4)

    debris = [o for o in ds.objects.values() if o.id != MISSION_CONTROL_ID]
    reach = [o for o in debris if o.id in f.reachable]
    lost = [o for o in debris if o.id not in f.reachable]
    size = 40 if len(ds.objects) > 60 else 120
    sc = ax.scatter([pos[o.id][0] for o in reach], [pos[o.id][1] for o in reach],
                    c=[o.severity for o in reach], cmap="YlOrRd", vmin=1, vmax=10,
                    s=size, edgecolors="black", linewidths=0.6, zorder=5)
    ax.scatter([pos[o.id][0] for o in lost], [pos[o.id][1] for o in lost], s=size,
               facecolors="white", edgecolors=ISLAND, linewidths=1.6, zorder=5)
    if MISSION_CONTROL_ID in ds.objects:
        ax.scatter(*pos[MISSION_CONTROL_ID], marker="*", s=size * 3, c="black", zorder=6)
    if labels:
        for o in ds.objects.values():
            x, y = pos[o.id]
            ax.annotate(o.name, (x, y), xytext=(6, 6), textcoords="offset points", fontsize=8, zorder=7)

    fig.colorbar(sc, ax=ax, orientation="horizontal", shrink=0.5, pad=0.02, aspect=30,
                 label="Severity (reachable objects)")
    legend = [
        Line2D([], [], color=TREE, lw=2.4, label="Mission Control tree"),
        Line2D([], [], color=ISLAND, lw=2.4, label="Isolated tree"),
        Line2D([], [], color=REPLACED, lw=3, label="Added by repair"),
        Line2D([], [], color=CUT, ls=":", lw=1.4, label="Restricted"),
        Line2D([], [], color=SPARE, lw=0.6, label="Unused corridor"),
        Line2D([], [], marker="*", color="black", ls="", ms=12, label="Mission Control"),
        Line2D([], [], marker="o", mfc="white", mec=ISLAND, ls="", ms=9, label="Unreachable object"),
    ]
    ax.legend(handles=legend, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, fontsize=9)
    ax.set_title(title or f"Forest cost {f.total_cost} · {len(f.unreachable)} unreachable", fontsize=12)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    return fig


STEP_COLOURS = {"accepted": REPLACED, "cycle": CUT, "restricted": SPARE}
STEP_WORDS = {"accepted": "accepted", "cycle": "rejected: would close a cycle",
              "restricted": "skipped: restricted"}


def draw_kruskal_step(ds: Dataset, steps: list[TraceStep], done: int,
                      pos: dict[int, tuple[float, float]] | None = None):
    """O1: the network after the first `done` Kruskal steps; the latest step is highlighted.

    Blue: corridors accepted so far. Faded red: rejected (cycle). Thick ring:
    the corridor being considered now. Filled blue nodes are joined to Mission
    Control, filled orange ones are in another tree, white ones are still alone.
    """
    pos = pos or layout(ds)
    labels = len(ds.objects) <= 40
    w = 1.0 if len(ds.objects) <= 60 else 0.5
    seen = steps[:done]
    status = {st.corridor.edge_id: st.status for st in seen}
    current = seen[-1] if seen else None

    dsu = DSU(ds.objects)
    for st in seen:
        if st.status == "accepted":
            dsu.union(st.corridor.u, st.corridor.v)

    fig, ax = plt.subplots(figsize=(9, 7.5))
    for c in ds.corridors:
        (x1, y1), (x2, y2) = pos[c.u], pos[c.v]
        stt = status.get(c.edge_id)
        if current is not None and c.edge_id == current.corridor.edge_id:
            continue  # drawn last, on top
        if stt == "accepted":
            style = dict(color=TREE, lw=2.6 * w, zorder=2)
        elif stt == "cycle":
            style = dict(color=CUT, lw=1.0 * w, alpha=0.35, zorder=1)
        elif stt == "restricted" or c.restricted:
            style = dict(color=CUT, ls=":", lw=1.2 * w, alpha=0.5, zorder=1)
        else:
            style = dict(color=SPARE, lw=0.7 * w, alpha=0.45, zorder=0)
        ax.plot([x1, x2], [y1, y2], solid_capstyle="round", **style)
        if labels and stt == "accepted":
            ax.text((x1 + x2) / 2, (y1 + y2) / 2, str(c.cost), fontsize=7, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8), zorder=4)
    if current is not None:
        c = current.corridor
        (x1, y1), (x2, y2) = pos[c.u], pos[c.v]
        colour = STEP_COLOURS[current.status]
        ax.plot([x1, x2], [y1, y2], color=colour, lw=7 * w, alpha=0.35, solid_capstyle="round", zorder=3)
        ax.plot([x1, x2], [y1, y2], color=colour, lw=2.6 * w, solid_capstyle="round", zorder=3,
                ls=":" if current.status == "restricted" else "-")
        if labels:
            ax.text(x1 + 0.35 * (x2 - x1), y1 + 0.35 * (y2 - y1), str(c.cost), fontsize=8, fontweight="bold",
                    ha="center", va="center", zorder=4,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=colour, lw=1.2))

    root = dsu.find(MISSION_CONTROL_ID) if MISSION_CONTROL_ID in ds.objects else None
    sizes: dict[int, int] = {}
    for oid in ds.objects:
        sizes[dsu.find(oid)] = sizes.get(dsu.find(oid), 0) + 1
    size = 40 if len(ds.objects) > 60 else 130
    for o in ds.objects.values():
        r = dsu.find(o.id)
        if o.id == MISSION_CONTROL_ID:
            ax.scatter(*pos[o.id], marker="*", s=size * 3, c="black", zorder=6)
            continue
        fc = TREE if r == root else (ISLAND if sizes[r] > 1 else "white")
        ax.scatter(*pos[o.id], s=size, facecolors=fc, edgecolors="black", linewidths=0.6, zorder=5)
        if labels:
            ax.annotate(o.name, pos[o.id], xytext=(6, 6), textcoords="offset points", fontsize=8, zorder=7)

    legend = [
        Line2D([], [], color=REPLACED, lw=4, label="This step: accepted"),
        Line2D([], [], color=CUT, lw=4, label="This step: rejected"),
        Line2D([], [], color=TREE, lw=2.6, label="Accepted so far"),
        Line2D([], [], color=CUT, lw=1.0, alpha=0.5, label="Rejected (cycle)"),
        Line2D([], [], color=CUT, ls=":", lw=1.2, label="Restricted"),
        Line2D([], [], color=SPARE, lw=0.7, label="Not looked at yet"),
        Line2D([], [], marker="o", mfc=TREE, mec="black", ls="", ms=9, label="Joined to Mission Control"),
        Line2D([], [], marker="o", mfc=ISLAND, mec="black", ls="", ms=9, label="In another tree"),
        Line2D([], [], marker="o", mfc="white", mec="black", ls="", ms=9, label="Still on its own"),
    ]
    ax.legend(handles=legend, loc="upper left", bbox_to_anchor=(1.02, 1), frameon=False, fontsize=9)
    if current is None:
        title = f"Step 0 of {len(steps)}: every object is its own tree"
    else:
        c = current.corridor
        title = (f"Step {done} of {len(steps)}: corridor #{c.edge_id} "
                 f"({ds.name(c.u)} – {ds.name(c.v)}, cost {c.cost}) {STEP_WORDS[current.status]}\n"
                 f"{current.components} separate trees · forest cost so far {current.cost_so_far}")
    ax.set_title(title, fontsize=11)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    return fig


def close(fig) -> None:
    plt.close(fig)

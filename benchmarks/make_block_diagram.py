"""Draws the system block diagram for the report: docs/figures/block_diagram.png"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent.parent / "docs" / "figures" / "block_diagram.png"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK_2, SURFACE, NEUTRAL = "#0b0b0b", "#52514e", "#fcfcfb", "#f1f0ec"

fig, ax = plt.subplots(figsize=(11, 6.6))
fig.patch.set_facecolor(SURFACE)
ax.set_xlim(0, 110)
ax.set_ylim(0, 66)
ax.axis("off")

W, H = 20, 7.5


def box(x, y, title, sub, color, w=W, h=H):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2",
                                fc="white", ec=color, lw=2))
    ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center", fontsize=9.5, fontweight="bold", color=INK)
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=7.8, color=INK_2)
    return (x, y, w, h)


def arrow(a, b, side_a="r", side_b="l", label=None, color=INK_2, dashed=False, rad=0.0):
    def pt(bx, side):
        x, y, w, h = bx
        return {"r": (x + w + 0.4, y + h / 2), "l": (x - 0.4, y + h / 2),
                "t": (x + w / 2, y + h + 0.4), "b": (x + w / 2, y - 0.4)}[side]
    p, q = pt(a, side_a), pt(b, side_b)
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=12, lw=1.4, color=color,
                                 ls="--" if dashed else "-", connectionstyle=f"arc3,rad={rad}"))
    if label:
        ax.text((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 1.3, label, ha="center", fontsize=7.5, color=INK_2,
                bbox=dict(fc=SURFACE, ec="none", pad=0.5))


def band(y, h, text, color):
    ax.add_patch(FancyBboxPatch((1, y), 108, h, boxstyle="round,pad=0,rounding_size=1.5", fc=NEUTRAL, ec="none"))
    ax.text(2.5, y + h - 1.6, text, fontsize=9, fontweight="bold", color=color, va="top")


band(45, 19, "Part A — Greedy (network)", BLUE)
band(24, 19, "Part C — Integration", INK_2)
band(2, 20, "Part B — Fleet loading: exact DP + bonus approximation", AQUA)

inp = box(3, 51, "Input CSVs", "objects · corridors\ncraft · jobs", INK_2, w=16)
val = box(23, 51, "Loader", "validate, report\nall problems", INK_2, w=16)
flt = box(43, 51, "Filter", "drop restricted\ncorridors", BLUE, w=16)
kru = box(63, 51, "Kruskal + DSU", "sort (cost, −sev, id)\nunion by rank", BLUE, w=22)
frs = box(89, 51, "Forest", "edges, cost,\nunreachable", BLUE, w=18)

sens = box(21, 29, "Sensitivity", "remove 2 highest-\nseverity objects, rerun", INK_2, w=18)
cmp_ = box(42, 29, "Compare", "vs full rerun:\ncost, edges, time", ORANGE, w=18)
rep = box(63, 29, "Local repair", "3 extra restrictions:\ncheapest crossing edge", ORANGE, w=22)
jobs = box(89, 29, "Reachable jobs", "keep jobs on objects\nlinked to Mission Ctl", INK_2, w=18)

outp = box(3, 7.2, "Outputs", "CLI · GUI · CSV export\nfigures · report", INK_2, w=18)
bt = box(41, 11, "Backtrack", "job → craft plan,\ntotal risk", AQUA, w=18, h=6.5)
dp = box(63, 11, "Multi-knapsack DP", "exact; state = fuel\nleft on every craft", AQUA, w=22, h=6.5)
gr = box(63, 3, "Greedy (bonus)", "risk/fuel order, best fit\n+ upper bound", AQUA, w=22, h=6.5)
ovs = box(89, 7.2, "Oversized filter", "drop jobs heavier\nthan every craft", AQUA, w=18)

arrow(inp, val)
arrow(val, flt)
arrow(flt, kru)
arrow(kru, frs)
arrow(kru, rep, "b", "t", "sorted order + tree", dashed=True, color=ORANGE)
arrow(rep, cmp_, "l", "r")
arrow(rep, jobs, "r", "l", dashed=True, color=ORANGE)
arrow(frs, jobs, "b", "t", "reachable set")
arrow(jobs, ovs, "b", "t")
arrow(ovs, dp, "l", "r")
arrow(ovs, gr, "l", "r", dashed=True)
arrow(dp, bt, "l", "r")
arrow(bt, outp, "l", "r")
arrow(gr, outp, "l", "r", dashed=True)
arrow(sens, val, "t", "b", "modified dataset", dashed=True)

fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor=SURFACE)
print("Saved", OUT)

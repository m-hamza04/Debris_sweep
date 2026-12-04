"""Phase 6 benchmarks (M14). Writes CSVs + PNG charts to docs/figures/.

    python benchmarks/run_benchmarks.py            # full run (a few minutes)
    python benchmarks/run_benchmarks.py --quick    # smaller sweep for a smoke check

Every dataset comes from the seeded generator, so runs repeat (D5).
Times are the median of several runs, with garbage collection off while timing.
"""
from __future__ import annotations

import argparse
import csv
import gc
import math
import platform
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from debrissweep.approx import greedy, upper_bound  # noqa: E402
from debrissweep.generator import generate  # noqa: E402
from debrissweep.knapsack import solve  # noqa: E402
from debrissweep.kruskal import kruskal  # noqa: E402
from debrissweep.models import Craft, Job  # noqa: E402
from debrissweep.repair import repair  # noqa: E402

OUT = ROOT / "docs" / "figures"

# Reference palette (dataviz skill), first three categorical slots: validated all-pairs.
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK_2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"


def style() -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "lines.linewidth": 2, "lines.markersize": 7, "font.size": 10,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": INK,
        "legend.frameon": False,
    })


def timed(fn, repeats: int) -> float:
    """Median seconds over `repeats` runs."""
    times = []
    gc.disable()
    try:
        for _ in range(repeats):
            t = time.perf_counter()
            fn()
            times.append(time.perf_counter() - t)
    finally:
        gc.enable()
    return statistics.median(times)


def write_csv(name: str, rows: list[dict]) -> None:
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def fit_through_origin(xs, ys) -> float:
    return sum(x * y for x, y in zip(xs, ys)) / sum(x * x for x in xs)


# ---------------------------------------------------------------- Part A: Kruskal
def bench_kruskal(quick: bool) -> list[dict]:
    rows = []
    ratios = [1, 2, 4, 8, 16, 32, 64] if not quick else [1, 4, 16]
    sizes = [25, 50, 100, 150, 200] if not quick else [50, 200]
    for n in sizes:
        for ratio in ratios:
            ds = generate(n_objects=n, extra_edge_ratio=ratio, restricted_ratio=0, seed=n * 100 + ratio)
            m = len(ds.corridors)
            t = timed(lambda: kruskal(ds), 7)
            rows.append({"n": n + 1, "m": m, "m_log2_n": round(m * math.log2(n + 1)),
                         "ms": round(t * 1e3, 4)})
    write_csv("kruskal", rows)

    xs, ys = [r["m_log2_n"] for r in rows], [r["ms"] for r in rows]
    c = fit_through_origin(xs, ys)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.scatter(xs, ys, s=36, color=BLUE, edgecolors=SURFACE, linewidths=1.5, zorder=3,
               label="Measured run")
    xmax = max(xs)
    ax.plot([0, xmax], [0, c * xmax], color=INK_2, ls="--", lw=1.5, zorder=2,
            label=f"Fit: {c * 1e3:.3f} µs × m·log₂n")
    ax.set_xlabel("m · log₂ n   (corridors × log of objects)")
    ax.set_ylabel("Time (ms)")
    ax.set_title("Part A: Kruskal time grows in line with m log n")
    ax.set_xlim(0)
    ax.set_ylim(0)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "kruskal.png", dpi=160)
    plt.close(fig)
    return rows


# ---------------------------------------------------------------- Part A: repair
def bench_repair(quick: bool) -> list[dict]:
    rows = []
    sizes = [100, 200, 500, 1000, 2000, 5000] if not quick else [100, 500]
    for n in sizes:
        ds = generate(n_objects=n, extra_edge_ratio=3, restricted_ratio=0, seed=n)
        base = kruskal(ds)
        extra = random.Random(n).sample(sorted(base.edge_ids), 3)  # 3 tree edges (D8)
        t_local = timed(lambda: repair(ds, base, extra), 7)
        t_full = timed(lambda: kruskal(ds, extra), 7)
        assert repair(ds, base, extra).forest.edge_ids == kruskal(ds, extra).edge_ids
        rows.append({"n": n + 1, "m": len(ds.corridors), "local_ms": round(t_local * 1e3, 4),
                     "full_ms": round(t_full * 1e3, 4), "speedup": round(t_full / t_local, 2)})
    write_csv("repair", rows)

    ns = [r["n"] for r in rows]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(ns, [r["full_ms"] for r in rows], marker="o", color=ORANGE, label="Full Kruskal rerun",
            markeredgecolor=SURFACE, markeredgewidth=1.5)
    ax.plot(ns, [r["local_ms"] for r in rows], marker="o", color=BLUE, label="Local repair",
            markeredgecolor=SURFACE, markeredgewidth=1.5)
    last = rows[-1]
    ax.annotate(f"{last['full_ms']:.1f} ms", (ns[-1], last["full_ms"]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.annotate(f"{last['local_ms']:.1f} ms  ({last['speedup']:.1f}× faster)", (ns[-1], last["local_ms"]),
                xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_xlabel("Objects n   (m ≈ 4n corridors)")
    ax.set_xlim(0)
    ax.set_ylabel("Time to handle 3 restricted tree edges (ms)")
    ax.set_title("Part A: local repair vs. full rerun")
    ax.set_ylim(0)
    ax.margins(x=0.25)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "repair.png", dpi=160)
    plt.close(fig)
    return rows


# ---------------------------------------------------------------- Part B: DP
def bench_dp(quick: bool) -> list[dict]:
    rows = []
    n_jobs = 20
    sweeps = {
        1: [100, 300, 1000, 3000, 10000],
        2: [10, 20, 40, 80, 150],
        3: [5, 10, 15, 20, 30, 40, 50],
    } if not quick else {1: [100, 1000], 2: [10, 40], 3: [5, 20]}
    for k, caps in sweeps.items():
        for cap in caps:
            rng = random.Random(k * 1000 + cap)
            craft = [Craft(i, f"c{i}", cap) for i in range(1, k + 1)]
            jobs = [Job(i, i, rng.randint(1, max(1, cap // 3)), rng.randint(1, 100)) for i in range(1, n_jobs + 1)]
            plan = solve(craft, jobs)
            t = timed(lambda: solve(craft, jobs), 3 if cap * k > 60 else 5)
            bound = n_jobs * k * (cap + 1) ** k
            rows.append({"k": k, "capacity": cap, "N": n_jobs, "bound_N_k_prodC": bound,
                         "states_explored": plan.states_explored, "ms": round(t * 1e3, 3)})
    write_csv("dp", rows)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    for k, color in zip((1, 2, 3), (BLUE, ORANGE, AQUA)):
        pts = [r for r in rows if r["k"] == k]
        ax.plot([r["bound_N_k_prodC"] for r in pts], [r["ms"] for r in pts], marker="o", color=color,
                label=f"{k} craft", markeredgecolor=SURFACE, markeredgewidth=1.5)
        last = pts[-1]
        ax.annotate(f"{k} craft", (last["bound_N_k_prodC"], last["ms"]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Bound N · k · ∏(Cⱼ + 1)  (log scale, N = 20 jobs)")
    ax.set_ylabel("Time (ms, log scale)")
    ax.set_title("Part B: DP time follows the N·k·∏(C+1) bound")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "dp.png", dpi=160)
    plt.close(fig)
    return rows


# ---------------------------------------------------------------- Bonus: greedy approximation
def bench_approx(quick: bool) -> list[dict]:
    """Quality: greedy / optimum on random instances. Speed: DP vs greedy as capacity grows.
    Scale: greedy vs the fractional upper bound on fleets far beyond the DP's reach."""
    quality = []
    per_k = {1: 300, 2: 200, 3: 100} if not quick else {1: 40, 2: 20, 3: 10}
    for k, count in per_k.items():
        for seed in range(count):
            rng = random.Random(k * 10_000 + seed)
            caps = [rng.randint(10, 40 if k < 3 else 25) for _ in range(k)]
            craft = [Craft(i + 1, f"c{i + 1}", c) for i, c in enumerate(caps)]
            jobs = [Job(i, i, rng.randint(1, max(caps)), rng.randint(1, 100)) for i in range(1, 21)]
            opt = solve(craft, jobs).total_risk
            g = greedy(craft, jobs).total_risk
            quality.append({"k": k, "seed": seed, "capacities": "/".join(map(str, caps)), "optimum": opt,
                            "greedy": g, "ratio": round(g / opt, 4) if opt else 1.0})
    write_csv("approx_quality", quality)

    speed = []
    caps = [10, 20, 40, 80, 150] if not quick else [10, 40]
    for cap in caps:
        rng = random.Random(cap)
        craft = [Craft(1, "a", cap), Craft(2, "b", cap)]
        jobs = [Job(i, i, rng.randint(1, max(1, cap // 3)), rng.randint(1, 100)) for i in range(1, 21)]
        speed.append({"k": 2, "capacity": cap, "N": 20,
                      "dp_ms": round(timed(lambda: solve(craft, jobs), 3) * 1e3, 3),
                      "greedy_ms": round(timed(lambda: greedy(craft, jobs), 7) * 1e3, 4)})
    write_csv("approx", speed)

    scale = []
    for n in ([1_000, 10_000, 100_000] if not quick else [1_000, 10_000]):
        rng = random.Random(n)
        craft = [Craft(i, f"c{i}", 500) for i in range(1, 11)]
        jobs = [Job(i, i, rng.randint(1, 120), rng.randint(1, 500)) for i in range(1, n + 1)]
        g = greedy(craft, jobs).total_risk
        ub = float(upper_bound(craft, jobs))
        scale.append({"k": 10, "capacity": 500, "N": n, "dp_states": 501 ** 10,
                      "greedy_ms": round(timed(lambda: greedy(craft, jobs), 3) * 1e3, 2),
                      "greedy_risk": g, "upper_bound": round(ub, 1), "pct_of_bound": round(100 * g / ub, 2)})
    write_csv("approx_scale", scale)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
    colors = {1: BLUE, 2: ORANGE, 3: AQUA}
    for k in (1, 2, 3):
        rs = [100 * r["ratio"] for r in quality if r["k"] == k]
        jitter = random.Random(k)
        a1.scatter([k + jitter.uniform(-0.18, 0.18) for _ in rs], rs, s=14, alpha=0.45, color=colors[k],
                   edgecolors="none", zorder=2)
        med = statistics.median(rs)
        a1.plot([k - 0.28, k + 0.28], [med, med], color=INK, lw=2, zorder=3)
        a1.text(k, 60, f"median {med:.1f}%" + chr(10) + f"worst {min(rs):.1f}%", ha="center", va="center",
                fontsize=8.5, color=INK)
    a1.axhline(50, color=INK_2, ls="--", lw=1.2)
    a1.text(0.55, 51.5, "proven floor for 1 craft (50%)", fontsize=8.5, color=INK_2)
    a1.set_xticks([1, 2, 3], ["1 craft", "2 craft", "3 craft"])
    a1.set_xlim(0.5, 3.5)
    a1.set_ylim(45, 101)
    a1.set_ylabel("Greedy risk as % of the optimum")
    a1.set_title("Quality: random instances, 20 jobs")

    xs = [r["capacity"] for r in speed]
    a2.plot(xs, [r["dp_ms"] for r in speed], marker="o", color=ORANGE, label="Exact DP",
            markeredgecolor=SURFACE, markeredgewidth=1.5)
    a2.plot(xs, [r["greedy_ms"] for r in speed], marker="o", color=BLUE, label="Greedy",
            markeredgecolor=SURFACE, markeredgewidth=1.5)
    for key, lab in (("dp_ms", "Exact DP"), ("greedy_ms", "Greedy")):
        a2.annotate(f"{lab}: {speed[-1][key]:.3g} ms", (xs[-1], speed[-1][key]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=8.5, color=INK)
    a2.set_yscale("log")
    a2.set_xlabel("Capacity of each of 2 craft")
    a2.set_ylabel("Time (ms, log scale)")
    a2.set_title("Speed: 20 jobs, 2 craft")
    a2.set_xlim(0, max(xs) * 1.45)
    a2.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "approx.png", dpi=160)
    plt.close(fig)
    return quality + speed + scale


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--quick", action="store_true")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    style()
    print(f"Python {platform.python_version()} on {platform.platform()} / {platform.processor() or 'cpu'}")
    for name, fn in (("Kruskal", bench_kruskal), ("Repair", bench_repair), ("DP", bench_dp),
                     ("Approx", bench_approx)):
        t = time.perf_counter()
        rows = fn(a.quick)
        print(f"{name}: {len(rows)} runs in {time.perf_counter() - t:.1f}s")
        for r in rows[-12:]:
            print("   ", r)
    print(f"Wrote CSVs and PNGs to {OUT}")


if __name__ == "__main__":
    main()

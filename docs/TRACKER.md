# DebrisSweep — Tracker

Deadline: **Sun 15 Nov 2026**. Status: `Not started` · `In progress` · `Done` · `Blocked`.
Feature IDs (M#/O#) and decisions (D#) are in [DECISIONS.md](DECISIONS.md).

| Phase | Task | Features | Deliverable | Day | Status |
| --- | --- | --- | --- | --- | --- |
| 0. Setup | Answer open questions, fix CSV formats | — | DECISIONS.md | 1 | Done |
| 0. Setup | Repo, folder layout, requirements, pytest config | — | Repo skeleton | 1 | Done |
| 1. Data | Sample worked-example CSVs + hand-computed expected results | M2 | `data/sample/` | 1 | Done |
| 1. Data | CSV loaders + validation | M1 | `loader.py` + tests | 1 | Done |
| 1. Data | Seeded random generator (up to 200 objects), disconnected case | M2 | `generator.py`, `data/stress200/`, `data/disconnected/` | 1 | Done |
| 2. Part A | DSU (union by rank + path compression) | M4 | `dsu.py` + tests | 2 | Done |
| 2. Part A | Kruskal: restricted filter, tie-break, forest, unreachable report | M3–M6 | `kruskal.py` + tests vs networkx | 2 | Done |
| 3. Repair | Restrict 3 more corridors; local repair vs full rerun | M7 | `repair.py` + comparison | 3 | Done |
| 4. Part B | Multiple-knapsack DP, backtracking, oversized filter, over-demand | M8–M10 | `knapsack.py` + tests vs brute force | 2–3 | Done |
| 5. Part C | Pipeline A → B and command-line tool | M11 | `pipeline.py`, `cli.py`, `main.py` | 4 | Done |
| 5. Part C | Worked example + sensitivity test | M12 | `report.py`, EXPECTED.md | 4 | Done |
| 5. GUI | Streamlit app: load CSVs, run A–C, show tables + network figure | M15 | `app/app.py`, `viz.py` (network figure) | 5 | Done |
| 6. Analysis | Hypothesis checks, benchmarks, network figure, charts | M13, M14 | `benchmarks/run_benchmarks.py`, `docs/figures/` | 6 | Done |
| 6. Analysis | Proofs (greedy-choice, optimal substructure), complexity | M14 | `docs/ANALYSIS.md` | 6 | Done |
| 7. Report | CEP report and slides | — | `docs/report/DebrisSweep_CEP_Report.docx` (+ PDF) | 7 | In progress |
| 8. Bonus | NP-hardness proof + greedy approximation for Part B, upper bound, benchmark | B1 | `approx.py`, `test_approx.py`, ANALYSIS.md §3.7, §4.4, `figures/approx.png` | 1 (9 Nov) | Done |
| 8. Optional | Kruskal step-by-step animation | O1 | `kruskal_trace()`, `viz.draw_kruskal_step()`, GUI tab | 1 (9 Nov) | Done |
| 8. Optional | What-if editing | O2 | `app/whatif.py`, GUI tab, `test_whatif.py` | 1 (9 Nov) | Done |
| 8. Optional | Export results to CSV | O3 | `export.py`, CLI `--export`, GUI download buttons | 1 (9 Nov) | Done |
| 8. Optional | Benchmark page | O4 | `bench.py`, GUI tab | 1 (9 Nov) | Done |

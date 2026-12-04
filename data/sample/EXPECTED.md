# Worked example — expected results (hand-computed)

Used as the oracle for tests. Edge numbers are `edge_id` from `corridors.csv`.

## What the sample data exercises

| Case | Where |
| --- | --- |
| Restricted corridor that cuts objects off | Edge 14 (7–9) is restricted, so objects 9 and 10 are unreachable |
| Restricted corridor with no effect | Edge 17 (0–8) |
| Cheap restricted corridor that would have reached an isolated object | Edge 21 (3–10, cost 1) |
| Expensive corridors never chosen | Edges 18, 19, 20 (cost 8–10) |
| Equal-cost tie-break on severity | Cost 4: edge 4 (sev 19) before edges 1 and 11 (sev 10 each) |
| Equal-cost tie-break on edge id | Edges 1 and 11 both cost 4, sev 10 → edge 1 first |
| Oversized job | Job 11 needs 25 fuel; largest craft holds 20 |
| Over-demand | Reachable jobs need 65 fuel; fleet holds 45 |
| Jobs on unreachable objects | Jobs 9 and 10 (objects 9, 10) must be dropped in Part C |

## Part A — spanning forest

Network: 10 debris objects + Mission Control, 21 corridors (3 restricted: 14, 17, 21).

Sorted order of the 18 usable corridors (cost, −severity sum, edge id): 9, 7, 15, 6, 5, 4, 1, 11, 16, 8, 3, 10, 2, 12, 13, 20, 19, 18.

| Component | Edges | Cost |
| --- | --- | --- |
| Mission Control (0–8) | 9, 7, 6, 5, 4, 1, 11, 3 | 27 |
| Isolated (9, 10) | 15 | 2 |
| **Forest total** | 9 edges | **29** |

Unreachable from Mission Control: Sat-India (9), Sat-Juliet (10).

## Part A — repair after restricting edges 4, 3, 12

| Removed | Tree edge? | Replacement | Why |
| --- | --- | --- | --- |
| 12 | No | — | Not in the tree, nothing to repair |
| 4 (1–2, cost 4) | Yes | 16 (2–3, cost 5) | Ties with edge 8 at cost 5; higher severity sum (15 vs 9) |
| 3 (0–7, cost 5) | Yes | 10 (6–8, cost 6) | Cheapest non-restricted edge across the cut |

Repaired Mission Control tree cost: 27 − 4 + 5 − 5 + 6 = **29** (must equal a full rerun).

## Part B — fleet loading (jobs on reachable objects only)

Jobs 9 and 10 are dropped (objects 9, 10 unreachable). Job 11 (25 fuel) is oversized. Jobs 1–8 need 65 fuel; the fleet holds 45.

| Craft | Capacity | Jobs | Fuel used | Risk |
| --- | --- | --- | --- | --- |
| Sweeper-1 | 20 | 1, 5 | 20 | 165 |
| Sweeper-2 | 15 | 2 | 14 | 90 |
| Sweeper-3 | 10 | 3, 7 | 10 | 60 |
| **Total** | 45 | 5 jobs | 44 | **315** |

Left out (over-demand): jobs 4, 6, 8. Oversized: job 11. Brute force over all 4⁸ assignments confirms 315.

The best total is not unique: Sweeper-2 = jobs 3 + 8 (15 fuel, 95) and Sweeper-3 = jobs 4 + 7 (9 fuel, 55) also gives 315 with 44 fuel. Tests check the total (315), not the exact assignment.

## Part C — sensitivity test (base network, D25)

Remove the 2 highest-severity objects, Sat-Alpha (1, sev 10) and RB-Bravo (2, sev 9), with their corridors and jobs.

| Measure | Baseline | Without top 2 | Change |
| --- | --- | --- | --- |
| Mission Control tree cost | 27 | 24 | −3 |
| Reachable objects | 8 | 6 | −2 |
| Jobs loaded | 5 | 6 | +1 |
| Total risk removed | 315 | 250 | −65 |

No object becomes unreachable: Mission Control still reaches everything through edge 3 (0–7).

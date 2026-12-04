# DebrisSweep — Correctness and Complexity Analysis

Proofs for Part A (greedy), the local repair, and Part B (DP), followed by the measured benchmarks.
Code references are to `debrissweep/`. Decisions (D#) are in [DECISIONS.md](DECISIONS.md).

**Notation.** G = (V, E) is the corridor network, with n = |V| objects (Mission Control included) and m = |E| corridors.
G' = (V, E') is G without restricted corridors. There are k craft with capacities C_1..C_k, and N jobs with fuel w_i and risk v_i.

---

## 1. Part A — Kruskal with DSU (`kruskal.py`, `dsu.py`)

### 1.0 Why Kruskal and not Prim

Both algorithms run in O(m log n) here: Kruskal with sorting plus DSU, and Prim with a binary heap. Kruskal fits this problem better for four reasons:

1. **Disconnected input.** Prim grows a single tree from a root, so it covers only Mission Control's component. It would need restarting from every unvisited node to build a forest. Kruskal returns the minimum spanning forest with no change to the algorithm (1.5).
2. **Tie-break.** The D6 rule is a property of an edge, so it becomes part of a single sort key. In Prim, ties would be settled by heap order inside a growing cut, which is harder to state and to prove.
3. **Free reachability.** The DSU already holds the components when Kruskal finishes, so the unreachable objects come at no extra cost.
4. **Reuse for repair.** The sorted corridor list is kept and reused by the local repair (D21). Prim leaves nothing comparable behind.

Prim with a Fibonacci heap (O(m + n log n)) is only asymptotically better on dense graphs. With n ≤ 201 and m ≤ ~20k, the difference does not matter.

### 1.1 The order on corridors

Corridors are sorted by the key (cost, −(sev_u + sev_v), edge_id) (D6). Edge ids are unique, so this is a **strict total order** ≺ on E'. Write e ≺ f when e comes first.

≺ refines cost order (cost is the first key). Any forest that is minimum under ≺ is therefore also minimum in total cost. Among the forests of equal cost, ≺ picks the one that favours high-severity corridors. Because ≺ is strict, the minimum spanning forest (MSF) under it is **unique** (D22). That is why the tests compare exact edge sets, not just costs.

### 1.2 Cut property (lemma)

> Let (S, V∖S) be a cut crossed by at least one edge of E', and let e be the ≺-smallest crossing edge. Then e belongs to the MSF of G'.

*Proof (exchange).* Suppose the MSF F* does not contain e = (u, v). u and v are joined by an edge, so they lie in the same component of G', and therefore in the same tree of F*. The path from u to v in F* crosses the cut at some edge f ≠ e. Because e is the smallest crossing edge, e ≺ f. Then F* − f + e is still a spanning forest with the same components, and it is strictly smaller under ≺. That contradicts F* being minimum. ∎

### 1.3 Greedy-choice property

> Every corridor Kruskal adds belongs to the MSF.

*Proof.* We prove the invariant "A ⊆ MSF", where A is the set of edges chosen so far, by induction. It holds for A = ∅.

Let Kruskal consider e = (u, v), with u and v in different DSU sets. Let C_u be u's set and take the cut (C_u, V∖C_u).
- No edge of A crosses this cut, because C_u is a component of A.
- Every edge f ≺ e was considered earlier. If f was rejected, its ends were already in the same set when it was rejected. Sets only merge, so f lies inside one set now and does not cross the cut.
- Every f ≺ e that was accepted is in A, so it does not cross either.

So e is the ≺-smallest edge crossing the cut. By the cut property e ∈ MSF, and A ∪ {e} ⊆ MSF. ∎

The **first** greedy choice is the special case A = ∅: the globally smallest corridor is always safe.

### 1.4 Optimal substructure

> Let e = (u, v) be the first edge chosen and let G'/e be G' with u and v merged into one node. If F_1 is the MSF of G'/e, then F_1 ∪ {e} is the MSF of G'.

*Proof.* Spanning forests of G' that contain e correspond one-to-one with spanning forests of G'/e (add or remove e). This correspondence keeps the ≺-order between any two forests, since both contain e. By 1.3 the MSF of G' contains e, so it is the image of the minimum forest of G'/e. ∎

Kruskal therefore solves the problem by making the greedy choice and solving the smaller instance that remains: the DSU merge *is* the contraction.

### 1.5 Disconnected networks give a spanning forest (no special case)

Kruskal rejects an edge only when its ends are already connected. So when it finishes, any two nodes joined by a path in G' are also joined in A. A therefore has exactly the components of G', with |A| = n − c edges for c components. When Mission Control's component is not all of V, the objects outside it are reported by name as unreachable (`ForestResult.unreachable`). The code never fails on a disconnected graph. This is checked on the `disconnected` dataset and on Hypothesis graphs with up to 4 islands.

### 1.6 Complexity

| Step | Cost |
| --- | --- |
| Drop restricted corridors | O(m) |
| Sort by the D6 key | O(m log m) = O(m log n), since m ≤ n² gives log m ≤ 2 log n |
| m `find` + ≤ n − 1 `union` (rank + path compression, D7) | O(m · α(n)) |
| Build components and reachability | O(n · α(n)) |
| **Total** | **O(m log n)** time, O(n + m) space |

The loop stops early once it has n − 1 edges (a spanning tree is complete). This makes it faster on connected graphs but does not change the bound.

---

## 2. Part A extension — local repair (`repair.py`)

Fact used throughout (**cycle property**, the dual of 1.2): with a strict order, an edge g = (x, y) is in the MSF of a graph H **iff** H has no x–y path made only of edges ≺ g.

### 2.1 Removing a non-tree corridor

Removing an edge only removes paths. So every MSF edge still meets the cycle property, and the forest is unchanged. The code records "no repair needed".

### 2.2 Removing a tree corridor

> Let F be the MSF of H, e ∈ F, and H' = H − e. Removing e splits its tree into sides S and S'. If some edge of H' crosses (S, S'), let f be the ≺-smallest one. Then F − e + f is the MSF of H'. If no edge crosses, F − e is the MSF of H'.

*Proof.* Every g ∈ F − e still has no path of smaller edges in H' (2.1's argument), so F − e ⊆ MSF(H').
- *No crossing edge:* S and S' are now separate components of H'. MSF(H') has (n − c − 1) edges, which is exactly |F − e|, so F − e is the whole forest.
- *Crossing edges exist:* H' has the same components as H, so MSF(H') needs one more edge than F − e. Every other cut that F − e must span is already crossed by it. The missing edge must cross (S, S'), and by the cut property it is f. ∎

### 2.3 Several restrictions (D8)

All newly restricted corridors are blocked before any repair, so a replacement can never be a corridor about to be removed. This is the same as two stages:
1. Remove the blocked non-tree corridors (2.1: the forest is unchanged).
2. Remove the blocked tree corridors one at a time (2.2 each time).

By induction, the result is the MSF of G' minus all restricted corridors. That is exactly what a full Kruskal rerun returns. The tests check equal **edge sets** on 150 random cases (`test_local_repair_equals_full_rerun`).

### 2.4 Complexity

| Step | Cost |
| --- | --- |
| Build tree adjacency | O(n) |
| Per removed tree edge: one BFS for side S | O(n) |
| Per removed tree edge: scan Kruskal's kept order (D21), stop at the first crossing edge | O(m) worst case, often much less |
| **Total for r removals** | **O(r (n + m))**, against O(m log n) for a full rerun |

---

## 3. Part B — multiple-knapsack DP (`knapsack.py`)

### 3.1 Problem

Maximise Σ v_i · x_ij subject to:
- Σ_i w_i · x_ij ≤ C_j for every craft j,
- Σ_j x_ij ≤ 1 for every job i,
- x_ij ∈ {0, 1}.

This is the 0/1 multiple-knapsack problem, which is NP-hard. So a pseudo-polynomial DP is the expected kind of exact method.

### 3.2 Recurrence

The state is r = (r_1, …, r_k), the fuel left on each craft. Let f(i, r) be the most risk achievable by deciding jobs 1..i so that exactly r fuel is left (−∞ if this is impossible).

```latex
f(0, C) = 0, \qquad f(0, r) = -\infty \ \ (r \neq C)
```

```latex
f(i, r) = \max\Big( f(i-1, r),\ \max_{j\,:\, r_j + w_i \le C_j} \big[ f(i-1, r + w_i e_j) + v_i \big] \Big)
```

The answer is max_r f(N, r). Each job is decided exactly once: skipped, or placed on one craft j. So **no job can be used twice or on two craft**, as the proposal requires.

### 3.3 Optimal substructure

> Take an optimal decision for jobs 1..i that leaves fuel r. Its decisions for jobs 1..i−1 must be optimal for the state r′ they leave, where r′ = r if job i was skipped and r′ = r + w_i e_j if it went on craft j.

*Proof (cut-and-paste).* Suppose a better set of decisions for jobs 1..i−1 also left r′. Swap it in, then make the same decision for job i. That reaches r with more risk, which contradicts optimality. ∎

So the recurrence considers every way an optimal solution can end, and f is correct by induction on i.

### 3.4 Implementation notes

- **Packed states.** r is stored as one integer with mixed-radix strides. Only reached states are kept (a dictionary), as decided in D2.
- **Backtracking.** One byte per state per job records which option produced the state (0 = skipped, j = craft j). Walking back from the best final state rebuilds the assignment in O(N).
- **Oversized jobs (M10).** If w_i > max_j C_j, the job fits no craft and x_ij = 0 is forced. Removing such jobs first keeps the optimum and makes N smaller.
- **Over-demand (M10).** The DP maximises over every feasible subset, so when not everything fits it returns the best partial plan. Jobs that fit some craft but were not loaded are listed as `unassigned`.
- **Ties.** Among optimal plans, the code picks the one that leaves the most fuel. The optimum may still not be unique (see EXPECTED.md), so tests check the total risk.

### 3.5 Complexity

| | Bound |
| --- | --- |
| States per layer | ≤ ∏_j (C_j + 1) |
| Transitions per state | k + 1 (skip, or one of k craft) |
| **Time** | **O(N · k · ∏(C_j + 1))**, as stated in the proposal |
| Space | O(N · ∏(C_j + 1)) bytes for backtracking, plus two layers of values |

The bound is **exponential in k**. This is why D2 caps the input at 3 craft of capacity 50 and 30 jobs. At those limits the bound is 30 · 3 · 51³ ≈ 11.9 M.

**In terms of total capacity.** Let C = Σ_j C_j. By the AM–GM inequality, ∏(C_j + 1) ≤ ((C + k)/k)^k. So:

```latex
T(N, k, C) = O\big(N \cdot k \cdot (C/k + 1)^{k}\big), \qquad S(N, k, C) = O\big(N \cdot (C/k + 1)^{k}\big)
```

For a fixed number of craft this is pseudo-polynomial: polynomial in N and in the *values* of the capacities, but not in their bit length.

### 3.6 Why brute force is infeasible

Brute force tries every assignment of each job to one of k craft or to nobody. That is (k + 1)^N assignments, each checked in O(N + k) time:

```latex
T_{\text{brute}}(N, k) = O\big((k+1)^{N} \cdot N\big)
```

| Jobs N | Craft k | Brute force: assignments | DP bound N·k·∏(C_j+1) (C_j = 50) |
| --- | --- | --- | --- |
| 8 | 3 | 4⁸ ≈ 65,536 | 3.2 M |
| 15 | 3 | 4¹⁵ ≈ 1.1 × 10⁹ | 6.0 M |
| 20 | 3 | 4²⁰ ≈ 1.1 × 10¹² | 8.0 M |
| 30 | 3 | 4³⁰ ≈ 1.2 × 10¹⁸ | 11.9 M |

At 10⁸ checks per second, 30 jobs would take about **365 years** by brute force. The DP needs about 12 million steps, which takes seconds. Brute force grows exponentially in N; the DP grows linearly in N. Brute force is only practical as a test oracle for N ≤ 8 (D14). It is cheaper than the DP only for very small N, as the first row shows.

### 3.7 Bonus: NP-hardness and the greedy approximation (`approx.py`)

**Fleet loading is NP-hard.** The decision version asks: can the craft remove at least risk R?

- *Weakly NP-hard for one craft.* Take a Subset Sum instance: numbers a_1..a_N and target T. Make one craft with capacity T and one job per number with fuel = risk = a_i. Risk T can be removed exactly when some subset sums to T. Subset Sum is NP-complete, so even k = 1 is NP-hard.
- *Strongly NP-hard when k is part of the input.* Take a Bin Packing instance: N items, k bins of size B. Make k craft of capacity B and one job per item with fuel = size and risk = 1. All N jobs can be loaded exactly when the items fit in k bins. Bin Packing is strongly NP-hard, so no pseudo-polynomial algorithm exists unless P = NP.

The DP of Section 3.5 is therefore as good as can be expected: it is pseudo-polynomial, and only for a fixed, small k. Its cost multiplies by about (C + 1) for every extra craft. At 10 craft of capacity 500 the state space is 501¹⁰ ≈ 10²⁷, so the DP cannot run at all.

**Algorithm.** Greedy by density, with best fit and a single-job rescue:

```text
GREEDY-LOAD(craft, jobs)
  drop jobs heavier than every craft (oversized)
  sort jobs by risk / fuel, highest first (ties: higher risk, lower id)
  for each job in that order:
      among craft with fuel left >= job.fuel, choose the one with the least fuel left
      if one exists: load the job on it
  best ← the single highest-risk job
  if best.risk > risk of the greedy plan: return the plan that loads only best
  return the greedy plan
```

**Time** O(N log N + N·k): the sort, then O(k) per job to find the best-fitting craft. **Space** O(N + k). This is independent of the capacities, so it handles any fleet.

**Guarantee for one craft (½-approximation).** Let jobs 1..p be the longest density-ordered prefix that fits, and job p+1 the first that does not. The fractional (LP) optimum takes jobs 1..p whole and part of job p+1, so OPT ≤ OPT_frac ≤ risk(1..p) + risk(p+1). Greedy loads all of 1..p, so greedy ≥ risk(1..p). The rescue gives at least risk(p+1). Therefore max(greedy, rescue) ≥ OPT / 2. The rescue matters: without it, one craft of capacity 10 with jobs (fuel 1, risk 2) and (fuel 10, risk 10) gives 2 instead of 10, and the ratio can be made arbitrarily bad (test `test_best_single_job_rescue`).

**More than one craft: a certificate for each instance.** No fixed ratio is claimed for k ≥ 2. Instead, every run also computes an **upper bound**: pool all fuel into one tank of Σ C_j and fill it fractionally by density, using only jobs that fit some craft. Every feasible plan is also feasible in this relaxation, so OPT ≤ bound. The ratio greedy / bound is then a *proven* lower bound on greedy / OPT for that instance, and it is computable even when the DP is not.

**When each method is used (D36).** The DP stays the default because it is optimal. `--method auto` (and the GUI) switch to greedy when ∏(C_j + 1) > 2,000,000, about 15× the D2 worst case.

---

## 4. Benchmarks (`benchmarks/run_benchmarks.py`)

Reproduce with `python benchmarks/run_benchmarks.py`. Raw results are in `docs/figures/*.csv`.
The machine used: Python 3.12.10, Windows 11, AMD Family 25 (Zen 3) CPU. Times are medians of 3–7 runs, so the exact numbers vary a little from run to run.

### 4.1 Kruskal follows m log n

![Kruskal time against m log n](figures/kruskal.png)

There are 35 runs, with n from 26 to 201 and m from 47 to 9,584. A line through the origin fits with time ≈ **0.19 µs × m·log₂n**, R² = **0.988**. That is consistent with the O(m log n) bound.

### 4.2 Local repair is about 2× faster than a full rerun

![Repair against full rerun](figures/repair.png)

| n | m | Local repair (ms) | Full rerun (ms) | Speed-up |
| --- | --- | --- | --- | --- |
| 101 | 382 | 0.59 | 0.90 | 1.5× |
| 201 | 782 | 0.97 | 1.72 | 1.8× |
| 501 | 1,986 | 2.83 | 5.02 | 1.8× |
| 1,001 | 3,981 | 6.71 | 16.64 | 2.5× |
| 2,001 | 7,986 | 9.42 | 21.98 | 2.3× |
| 5,001 | 19,984 | 38.93 | 74.50 | 1.9× |

In every run the forest is identical to a full rerun.

The gap is smaller than O(r(n + m)) against O(m log n) suggests, for two reasons:
- **Shared output step.** Both versions build the same output (components and reachability, O(n α(n))). At n = 5,001 that step takes 17 ms of the repair's 38 ms. Without it, the repair core is about 2.8× faster.
- **Python's sort.** `sorted` runs in C, so the log n factor in Kruskal is cheap compared with the Python-level loops in the repair.

The sizes above n = 201 go past the CEP limit on purpose, to show the trend.

### 4.3 DP time grows in proportion to the bound

![DP time against the N·k·∏(C+1) bound](figures/dp.png)

There are 17 runs with N = 20 jobs, k = 1, 2, 3 craft and capacities from 5 to 10,000. On a log-log scale the slope of time against N·k·∏(C_j + 1) is **0.96**, so time grows in proportion to the bound, as Section 3.5 predicts. The DP actually reaches 24–72% of the states the bound allows, because not every fuel combination can be produced by the job weights. The largest D2-sized run (3 craft × 50 fuel) takes 3.3 s.

### 4.4 Bonus: greedy quality and speed

![Greedy quality and speed against the DP](figures/approx.png)

**Quality** (`approx_quality.csv`): 600 random instances with 20 jobs, each solved exactly by the DP.

| Craft | Instances | Median greedy / optimum | Worst | Greedy optimal in |
| --- | --- | --- | --- | --- |
| 1 | 300 | 100.0% | 72.9% | 62% of instances |
| 2 | 200 | 97.4% | 75.3% | 31.5% |
| 3 | 100 | 94.6% | 72.5% | 17% |

The 1-craft worst case (72.9%) sits well above the proven 50% floor. Quality drops a little as craft are added, because a greedy choice cannot move jobs between craft later. On the worked example greedy removes 295 risk against the DP's 315 (93.7%).

**Speed** (`approx.csv`, 2 craft, 20 jobs): the DP grows with (C + 1)², from 2.8 ms at capacity 10 to 362 ms at capacity 150. Greedy stays at about 0.2 ms, roughly **1,900× faster** at the largest size.

**Scale** (`approx_scale.csv`, 10 craft of capacity 500, where the DP would need 501¹⁰ ≈ 10²⁷ states):

| Jobs N | Greedy time | Greedy / upper bound |
| --- | --- | --- |
| 1,000 | 17 ms | 99.86% |
| 10,000 | 229 ms | ≈ 100.0% |
| 100,000 | 3.0 s | 100.0% (equal to the bound, so optimal) |

With many small jobs the leftover space is tiny compared with the total capacity, so greedy comes within a fraction of a percent of the bound. Time grows as N log N, as predicted.

---

## 5. Test evidence

| What | How | Where |
| --- | --- | --- |
| MST / forest cost | Equal to networkx on the sample, the 200-object set, the disconnected set and 150 random Hypothesis graphs | `test_kruskal.py` |
| Tie-break | Ordering checks plus a hand-made case where severity decides the tree | `test_kruskal.py` |
| Local repair | Identical edge set to a full rerun on 150 random cases; the bridge-with-no-replacement case | `test_repair.py` |
| DP optimality | Equal to brute force (every job → craft assignment) on 200 random cases; feasibility of every plan | `test_knapsack.py` |
| Edge cases | Disconnected graph, over-demand, oversized job, no jobs, no craft, Mission Control isolated | all test files |
| End to end | Worked example against hand-computed EXPECTED.md; CLI; GUI loaded headless | `test_pipeline.py`, `test_app.py` |
| Greedy approximation (bonus) | Always feasible and never above the DP optimum or the upper bound (300 random cases); at least ½ of brute force with one craft (300 cases); the rescue case; 1,000 jobs on 10 craft | `test_approx.py` |
| Kruskal animation (O1) | The trace's accepted corridors equal `kruskal()`'s edges, in order; slider, buttons and Play in the GUI | `test_kruskal.py`, `test_app.py` |
| What-if editing (O2) | Unedited tables round-trip exactly; edits are listed and change results; bad edits are rejected by the loader | `test_whatif.py` |
| CSV export (O3) | Every table exported; CSV round trip; zip contents; CLI `--export` | `test_export.py` |
| Benchmark page (O4) | Quick benchmark runs from the GUI | `test_app.py` |

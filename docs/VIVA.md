# DebrisSweep — Viva Preparation Guide

Everything the team built, why each choice was made, and the algorithm analysis an examiner is likely to ask about. **Section 0 explains every technical term in plain words**, so start there if a term later on is unfamiliar. Sections 1–9 explain the project; Section 10 has the formulas and numbers to memorise; Section 11 is a bank of likely questions with short answers.

Full proofs are in [ANALYSIS.md](ANALYSIS.md), all decisions with reasons in [DECISIONS.md](DECISIONS.md), and the hand-computed worked example in [data/sample/EXPECTED.md](../data/sample/EXPECTED.md).

---

## 0. The basics: key terms explained

### 0.1 Reading time complexity (Big-O)

**Big-O** describes how the running time (or memory) *grows* as the input gets bigger, ignoring constant factors. It answers: "if I double the input, how much slower does it get?"

| Notation | Name | Doubling the input makes it… | Example |
| --- | --- | --- | --- |
| O(1) | Constant | no slower | Looking up a key in a dictionary |
| O(α(n)) | Inverse Ackermann | effectively no slower (α ≤ 4 in practice) | One DSU operation |
| O(log n) | Logarithmic | one step slower | Binary search |
| O(n) | Linear | 2× slower | Scanning a list once; BFS |
| O(n log n) | Linearithmic | a bit more than 2× slower | Sorting (merge sort, Python's `sorted`) |
| O(n²) | Quadratic | 4× slower | Comparing every pair |
| O(2ⁿ), O((k+1)ᴺ) | Exponential | *squared*; adding one item multiplies the work | Brute force over all assignments |

Variables used in this project:

| Symbol | Meaning |
| --- | --- |
| n | Number of objects (nodes), Mission Control included |
| m | Number of corridors (edges) |
| N | Number of jobs |
| k | Number of craft |
| C_j | Fuel capacity of craft j |
| r | Number of newly restricted corridors (3 in the brief) |

- **Worst case:** the bound holds for every input. All our bounds are worst case unless they say *amortised*.
- **Amortised:** the *average cost per operation over a whole sequence*. One DSU find can be slow, but it flattens the tree, so later finds are fast. Over m operations the total is O(m·α(n)).
- **Space complexity:** the same idea, for memory.

### 0.2 Graph terms

| Term | Plain meaning | In our project |
| --- | --- | --- |
| **Graph** | Dots (nodes or vertices) joined by lines (edges) | Objects joined by corridors |
| **Weighted graph** | Each edge has a number (weight or cost) | Corridor fuel cost |
| **Undirected** | An edge works both ways | A corridor can be travelled either way |
| **Path** | A sequence of edges from one node to another | A route from Mission Control to an object |
| **Cycle** | A path that comes back to where it started | Kruskal rejects a corridor that would create one |
| **Connected** | Every node can reach every other node | Not true in our example: Sat-India and Sat-Juliet are cut off |
| **Component** | A group of nodes that can all reach each other but nothing outside the group | Mission Control's group, and the isolated pair 9–10 |
| **Tree** | A connected graph with no cycles. A tree on n nodes always has exactly **n − 1 edges** | Mission Control's network |
| **Spanning tree** | A tree that includes *every* node of the graph | Only possible if the graph is connected |
| **Spanning forest** | One spanning tree per component, used when the graph is not connected | Our result: 2 trees |
| **Cut** | A split of the nodes into two groups; an edge "crosses" the cut if it has one end in each | Used in the correctness proofs and the repair |
| **Bridge** | An edge whose removal disconnects the graph | A restricted bridge with no replacement makes objects unreachable |
| **Parallel edges** | Two edges joining the same pair of nodes | Allowed; Kruskal takes the cheaper one |
| **Dense / sparse** | Many edges (m close to n²) / few edges (m close to n) | Our networks are sparse (m ≈ 2–4n) |

### 0.3 Minimum spanning tree (MST)

- **What:** among all spanning trees, the one with the **smallest total edge cost**. It connects everything as cheaply as possible, with no wasted (cycle-forming) edges.
- **Where it's used:** network design (cables, roads, pipelines), clustering, approximating harder problems.
- **Minimum spanning forest (MSF):** the same idea for a disconnected graph, giving one MST per component.
- **Uniqueness:** if all edge weights are different (or, as in our case, the tie-break makes them all compare differently), the MST is unique.

### 0.4 Kruskal's algorithm (Part A)

**Idea:** sort all edges from cheapest to most expensive, then go through them, keeping an edge only if it **joins two different groups** (it doesn't make a cycle). Stop once n − 1 edges are kept.

**Tiny example:** nodes A, B, C with edges A–B = 1, B–C = 2, A–C = 3.
1. Take A–B (cost 1): A and B are now in one group.
2. Take B–C (cost 2): C joins the group.
3. Skip A–C (cost 3): A and C are already connected, so it would make a cycle.

The MST costs 3.

- **Who / when:** Joseph Kruskal, 1956.
- **Paradigm:** greedy (always takes the cheapest safe edge).
- **Needs:** a fast way to answer "are these two nodes already in the same group?", which is the DSU (below).
- **Time: O(m log n).** Sorting the edges dominates: O(m log m), and since m ≤ n², log m ≤ 2 log n, so O(m log m) = O(m log n). The DSU work is only O(m·α(n)).
- **Space: O(n + m).**
- **Strength:** works on disconnected graphs with no change, giving a minimum spanning forest.

### 0.5 Prim's algorithm (the alternative we didn't choose)

**Idea:** start from one node and keep adding the cheapest edge that leaves the tree built so far, like a tree growing outwards.

- **Who / when:** Robert Prim, 1957 (found earlier by Jarník, 1930).
- **Paradigm:** greedy.
- **Needs:** a priority queue (heap) of edges leaving the tree.

| Version | Time |
| --- | --- |
| Binary heap | O(m log n) |
| Fibonacci heap | O(m + n log n) |
| Simple array (good for very dense graphs) | O(n²) |

- **Weakness for us:** it only covers the starting node's component, so a disconnected network needs extra work.

### 0.6 Disjoint-set union (DSU), also called union–find

**What:** a data structure that keeps track of which items are in the same group, with two operations:

- **find(x):** which group is x in? It returns the group's "root" (leader).
- **union(a, b):** merge the groups of a and b.

Each group is stored as a tree where each item points to a parent and the root points to itself. Two speed tricks:

| Trick | What it does | Why it helps |
| --- | --- | --- |
| **Union by rank** | When merging, hang the *shorter* tree under the *taller* one | Trees stay short, O(log n) tall |
| **Path compression** | After a find, point every node on the path straight at the root | The next find for those nodes is one step |

- **Time with both tricks:** O(α(n)) amortised per operation (Tarjan, 1975), so m operations take O(m·α(n)).
- **α(n), the inverse Ackermann function:** the inverse of an extremely fast-growing function, so it grows unbelievably slowly. It is at most 4 for any n smaller than the number of atoms in the universe. **Treat it as a constant.**
- **Space:** O(n).
- **In Kruskal:** "does this corridor make a cycle?" becomes "are both ends already in the same group?", which is two finds.

### 0.7 BFS (breadth-first search)

**What:** explore a graph level by level from a start node: first its neighbours, then their neighbours, and so on, using a queue.

- **Time: O(n + m),** since every node and edge is visited once.
- **Space: O(n).**
- **In our project:** the local repair runs one BFS over the tree to find which objects are on one side of the removed corridor.

### 0.8 Algorithm paradigms

| Paradigm | Idea | Works when | Our use |
| --- | --- | --- | --- |
| **Greedy** | Make the best-looking choice now and never undo it | The problem has the **greedy-choice property** (a locally best choice is part of some optimal answer) **and optimal substructure** | Kruskal (Part A); the bonus approximation |
| **Dynamic programming (DP)** | Break the problem into overlapping subproblems, solve each **once**, store the answers, and combine them | The problem has **optimal substructure** **and overlapping subproblems** | Fleet loading (Part B) |
| **Brute force** (exhaustive search) | Try every possibility | Only tiny inputs | Test oracle for the DP |
| **Approximation algorithm** | Give up guaranteed optimality for speed, but *prove* how close the answer is | The exact problem is NP-hard | Bonus greedy loader |

- **Greedy-choice property:** some optimal solution includes the greedy choice. For MSTs this follows from the cut property.
- **Optimal substructure:** an optimal solution is built from optimal solutions to smaller subproblems.
- **Overlapping subproblems:** the same smaller subproblem appears many times. DP solves it once; plain recursion would solve it again and again.
- **Memoisation vs tabulation:** two ways to do DP. Memoisation is top-down recursion that caches answers. Tabulation is bottom-up and fills a table in order; ours is bottom-up, one job at a time.
- **State:** the information that describes a subproblem. For us it's the fuel left on each craft.
- **Recurrence:** the formula that computes a state's answer from smaller states.
- **Backtracking (in DP):** walking back through stored choices to recover *which* decisions gave the best value, not just the value.

### 0.9 The two key MST facts used in the proofs

- **Cut property:** for any cut, the cheapest edge crossing it belongs to the MST. *Why:* if the MST didn't use it, add it. That makes a cycle, which must cross the cut a second time through a more expensive edge. Remove that edge and you get a cheaper spanning tree, which is a contradiction.
- **Cycle property:** the most expensive edge on any cycle is **not** in the MST (it can always be replaced by the rest of the cycle).
- **Exchange argument:** the proof style above, "swap an edge of the supposed optimum for ours and show it doesn't get worse". This is the standard way to prove a greedy algorithm correct.

### 0.10 Knapsack problems (Part B)

| Variant | Rules | Solved by | Time |
| --- | --- | --- | --- |
| **Fractional knapsack** | Items can be split | Greedy by value/weight ratio, **optimal** | O(N log N) |
| **0/1 knapsack** | Each item taken whole or not at all, one bag | DP over capacity | O(N·C), pseudo-polynomial |
| **Multiple knapsack** (ours) | Several bags with different capacities; each item in **at most one** bag | DP over the capacity left in *every* bag | O(N·k·∏(C_j + 1)) |

- **Our mapping:** bag = craft, capacity = fuel, item = job, weight = fuel cost, value = risk removed.
- **Why greedy fails for 0/1:** one craft of capacity 10, jobs (fuel 1, risk 2) and (fuel 10, risk 10). Greedy by ratio takes the first job (ratio 2), then the big one no longer fits: risk 2 instead of 10.
- **Over-demand:** the jobs need more fuel than the fleet has, so some must be left out. The DP picks the best subset.

### 0.11 Complexity classes and hardness

| Term | Plain meaning |
| --- | --- |
| **Polynomial time** | Time like O(n), O(n²), O(n³): grows "reasonably". Considered efficient. |
| **Exponential time** | Time like O(2ⁿ): each extra item multiplies the work. Unusable beyond small inputs. |
| **Pseudo-polynomial** | Polynomial in the *numeric values* of the input (like capacity C), but not in the number of *bits* needed to write them. O(N·C) looks polynomial, but C = 1,000,000 takes only 20 bits to write, so the time is exponential in the input's size. Our DP is pseudo-polynomial. |
| **P** | Problems solvable in polynomial time (MST is in P). |
| **NP** | Problems where a proposed answer can be *checked* in polynomial time. |
| **NP-hard** | At least as hard as every problem in NP. No polynomial algorithm is known, and finding one would prove P = NP. |
| **NP-complete** | NP-hard and also in NP (for example, Subset Sum). |
| **Weakly NP-hard** | NP-hard, but solvable in pseudo-polynomial time (0/1 knapsack). |
| **Strongly NP-hard** | Stays hard even when the numbers are small, so no pseudo-polynomial algorithm exists unless P = NP (Bin Packing, and multiple knapsack when k varies). |
| **Reduction** | Proving problem B is hard by showing that any instance of a known-hard problem A can be turned into an instance of B. Then solving B fast would solve A fast. |
| **Subset Sum** | Given numbers and a target, is there a subset adding up exactly to the target? NP-complete. |
| **Bin Packing** | Can these items fit into k bins of size B? Strongly NP-hard. |

### 0.12 Approximation terms (bonus)

| Term | Plain meaning |
| --- | --- |
| **Approximation ratio** | A guarantee like "always at least ½ of the best possible". Ours is ½ for one craft. |
| **Density** | Value per unit of weight; for us, risk per unit of fuel. |
| **Best fit** | Put an item into the bin with the **least** room left that still fits it, which keeps big bins free for big items. |
| **LP relaxation / fractional relaxation** | Solve an easier version (here: items may be split, fuel pooled). Its answer is always ≥ the real optimum, so it is an **upper bound**. |
| **Certificate** | Proof of quality for one specific run: if greedy reaches 99.86% of the upper bound, it is provably at least 99.86% of the optimum. |
| **PTAS** (polynomial-time approximation scheme) | For any ε > 0, gets within (1 − ε) of the optimum in polynomial time, but the time grows very fast as ε shrinks. Chekuri and Khanna gave one for multiple knapsack. |
| **FPTAS** | A PTAS whose time is also polynomial in 1/ε. Multiple knapsack has none (unless P = NP). |

### 0.13 Other terms in this project

| Term | Plain meaning |
| --- | --- |
| **Tie-break** | The rule for choosing between equal options. Ours: equal cost → higher combined severity → lower edge id. |
| **Strict (total) order** | No two items ever compare equal. That's why our MST is unique. |
| **Local repair / incremental update** | Fixing an existing answer after a small change, instead of recomputing from scratch. |
| **Sensitivity analysis** | Change the input a little (remove the 2 most severe objects) and see how much the answer changes. |
| **Mixed-radix encoding** | Packing several numbers into one integer, like digits with different bases. We pack (fuel left on craft 1, 2, 3) into one dictionary key. |
| **Oracle (in testing)** | An independent, trusted way to get the right answer, used to check our code (networkx, brute force, hand calculations). |
| **Property-based testing (Hypothesis)** | Instead of a few hand-picked tests, state a rule ("our MST cost equals networkx's") and let the tool check it on hundreds of random inputs. |
| **Seeded random generator** | Random data that comes out the same every time for the same seed, so tests and benchmarks repeat exactly. |
| **Kessler syndrome** | The idea (Kessler, 1978) that once there's enough debris in orbit, collisions create more debris faster than it decays, in a chain reaction. It is why severity matters in our tie-break. |
| **Force-directed layout** | A way to draw a graph: edges act like springs and nodes push each other apart, so the picture settles into a readable shape. |

### 0.14 Every time complexity in one place

| What | Time | Space | One-line reason |
| --- | --- | --- | --- |
| DSU find / union | O(α(n)) amortised | O(n) total | Union by rank + path compression |
| Sorting m corridors | O(m log n) | O(m) | Comparison sort; log m ≤ 2 log n |
| **Kruskal (Part A)** | **O(m log n)** | O(n + m) | Sort dominates; DSU work is O(m·α(n)) |
| Prim (not used) | O(m log n) with a heap | O(n + m) | Each edge may update the heap |
| BFS | O(n + m) | O(n) | Each node and edge visited once |
| **Local repair, r removals** | **O(r·(n + m))** | O(n + m) | One BFS + at most one scan of the sorted list per removal |
| Full rerun (for comparison) | O(m log n) | O(n + m) | Kruskal again |
| **Multiple-knapsack DP (Part B)** | **O(N·k·∏(C_j + 1))** | O(N·∏(C_j + 1)) | Up to ∏(C_j+1) states per job, k + 1 choices each |
| Same, in total capacity C | O(N·k·(C/k + 1)^k) | O(N·(C/k + 1)^k) | AM–GM bound on the product |
| Backtracking | O(N) | — | One step back per job |
| Brute force (test oracle) | O((k + 1)^N · N) | O(N) | Every job goes to one of k craft or none |
| **Greedy approximation (bonus)** | **O(N log N + N·k)** | O(N + k) | Sort by density, then O(k) best-fit search per job |
| Upper bound | O(N log N) | O(N) | Same sort, one pass |
| Part C filtering | O(N) | O(N) | One reachability check per job |
| Sensitivity test | 2 × (Kruskal + DP) | same | Runs the whole pipeline twice |

---

## 1. The 60-second pitch

> DebrisSweep plans space-debris removal. It maps the CEP flood-relief scenario onto orbit: villages become debris objects, roads become transfer corridors, flooded roads become restricted corridors, trucks become cleanup craft and supply items become removal jobs.
>
> **Part A** is greedy: Kruskal's algorithm with a disjoint-set union finds the cheapest corridor network from Mission Control. If the network is split it returns a minimum spanning *forest* and names every unreachable object. Equal-cost ties go to the higher-severity objects. When three more corridors are restricted, the forest is *repaired locally* instead of recomputed, with an identical result 1.5–2.5× faster.
>
> **Part B** is dynamic programming: loading jobs onto craft is a 0/1 *multiple* knapsack. The DP's state is the fuel left on every craft, so no job can ever go on two craft. Backtracking recovers which craft takes which job.
>
> **Part C** joins them: only jobs on reachable objects reach Part B. A sensitivity test removes the two most severe objects and reruns everything.
>
> **Bonus:** we proved fleet loading is NP-hard and added a greedy approximation, guaranteed ½ of the optimum for one craft, with a proven upper bound for any fleet. It runs where the DP can't.
>
> On the worked example the forest costs **29**, two objects are unreachable, and the fleet removes **315** risk. **88 automated tests** check everything against networkx, brute force and hand calculations.

---

## 2. The scenario mapping

| CEP flood-relief brief | DebrisSweep | In the code |
| --- | --- | --- |
| Emergency operations centre | Mission Control, node 0 | `MISSION_CONTROL_ID = 0` (D4) |
| Village (population, severity 1–10) | Debris object (altitude, inclination, mass, severity 1–10) | `objects.csv` |
| Road with a cost | Transfer corridor with a fuel cost | `corridors.csv` |
| Submerged road | Restricted corridor (`restricted = 1`) | filtered before Kruskal |
| 3 more roads flood | 3 more corridors restricted | `scenario.json`: corridors 4, 3, 12 |
| Truck with capacity | Cleanup craft with fuel capacity | `craft.csv` |
| Supply item (weight, value) | Removal job (fuel cost, risk) | `jobs.csv` (D1) |
| Remove 2 most severe villages | Remove 2 most severe debris objects | sensitivity test |

**Why a new case study:** the brief asks for a new project mapped onto the same structure. Debris removal has the same two decisions: *what can we reach and how cheaply* (a spanning tree), and *what do we load given limited capacity* (a knapsack).

**Paradigms used:** greedy (Part A), dynamic programming (Part B), and approximation (bonus). The brief needs at least two.

---

## 3. System design

### 3.1 Data flow

![Block diagram](figures/block_diagram.png)

`CSV files → loader (validates) → Part A: filter restricted → sort → Kruskal + DSU → forest → (optional) local repair → reachable set → Part C: keep reachable jobs → Part B: drop oversized → DP (or greedy) → backtrack → outputs (CLI, GUI, CSV export, figures)`

### 3.2 Modules

| Module | Job | Why it's separate |
| --- | --- | --- |
| `models.py` | Plain dataclasses: DebrisObject, Corridor, Craft, Job, Dataset | Every part shares one vocabulary; frozen dataclasses can't be changed by accident |
| `loader.py` | Reads and validates the 4 CSVs, reports *every* problem with file and line | Bad input fails early with useful messages, not deep inside an algorithm |
| `dsu.py` | Disjoint-set union | Reused by Kruskal, the summary step and the animation |
| `kruskal.py` | Kruskal, tie-break order, step trace | Part A |
| `repair.py` | Local repair and comparison with a full rerun | Part A extension |
| `knapsack.py` | Multiple-knapsack DP, backtracking, brute-force oracle | Part B |
| `approx.py` | Greedy approximation and upper bound | Bonus |
| `pipeline.py` | Runs A → C → B; sensitivity test; DP-or-greedy choice | Part C |
| `report.py`, `export.py` | Result tables, CSV export | One source for CLI, GUI and files, so they always agree |
| `cli.py`, `app/app.py` | Command line and Streamlit GUI | Interfaces only; no algorithm code |
| `viz.py` | Network figure, animation frames | Drawing kept apart from logic |
| `generator.py`, `bench.py` | Seeded random datasets; quick benchmarks | Repeatable tests and benchmarks |

**Design principle:** the algorithm core uses only the Python standard library and never imports the GUI (D11). If the GUI broke, the algorithms and tests would still work, and the core can be explained without any framework code.

### 3.3 Technology choices

| Choice | Why |
| --- | --- |
| **Python 3.12** | Readable code that looks like the pseudocode; fast to write in a 1-week deadline. The cost is speed, which matters little at 200 objects. |
| **Standard library only for algorithms** | We implement Kruskal, DSU and the DP ourselves. networkx is used *only in tests*, as an independent check. |
| **Streamlit GUI** (D11) | File upload, tables and figures in a few hundred lines. Tkinter would need far more layout code. |
| **matplotlib** | Network figures and report charts. numpy comes with it and is used for the layout. |
| **CSV input** | Human-editable, easy to hand-check, and the brief's data is tabular. |
| **pytest + Hypothesis** | Hypothesis generates hundreds of random graphs and job sets, so the tests aren't limited to the cases we thought of. |

### 3.4 How the figures are made (a likely GUI question)

| Figure | How it's made | Regenerated when? |
| --- | --- | --- |
| Network figure (Network tab) | matplotlib draws a PNG on the server; Streamlit shows the image | Only when the data or the restrictions change. It is cached (`st.cache_data`), keyed by a hash of the input and the selected restrictions |
| Animation frames | One matplotlib PNG per step | Each frame is drawn once and cached; replaying is instant |
| Node positions | Force-directed layout (Fruchterman–Reingold) in numpy, fixed seed, Mission Control pinned at the centre (D26) | Cached per dataset, so the nodes don't jump between frames |
| Report charts (Benchmarks tab) | Static PNGs made by `benchmarks/run_benchmarks.py` | Never at run time; only when someone reruns the script |
| Quick benchmark chart | `st.line_chart`, drawn in the browser (Vega-Lite) | Every run; it is interactive (hover shows values) |
| All tables | Streamlit data frames, drawn in the browser | Every rerun; sortable and searchable |

**Why PNG for the network:** the same function makes the report figures and the CLI's `--figure` output, so the GUI, report and CLI show exactly the same picture. An interactive web graph (for example with Plotly) would allow zooming and hovering, but would be a second drawing system to maintain.

---

## 4. Part A — Kruskal's algorithm with DSU

### 4.1 Steps

1. **Filter:** drop restricted corridors. Safety is a hard constraint, never traded against cost.
2. **Sort** the usable corridors by the key **(cost, −(severity_u + severity_v), edge_id)**.
3. For each corridor in order, **union** its two ends if they're in different DSU sets, and keep the corridor.
4. **Stop early** once n − 1 corridors are chosen (the spanning tree is complete).
5. **Report:** components (Mission Control's first), reachable set, unreachable objects by name.

### 4.2 Why Kruskal and not Prim (a likely question)

| Reason | Kruskal | Prim |
| --- | --- | --- |
| Disconnected network | Gives a minimum spanning **forest** with no change | Only spans the root's component; needs restarting per component |
| Tie-break rule | It's a property of one edge, so it fits into the sort key | Must be built into the heap's comparison |
| Finding unreachable objects | The DSU already holds the components at the end, so it costs nothing extra | Needs a separate pass |
| Local repair | Reuses Kruskal's sorted list | No sorted list to reuse |
| Time | O(m log n) | O(m log n) with a binary heap; O(m + n log n) with a Fibonacci heap; O(n²) with an array |

Prim would win on very dense graphs (m ≈ n²) with the O(n²) array version, but at our scale (≤ 201 nodes) both take about a millisecond, and Kruskal's other advantages decide it.

### 4.3 The tie-break

- **Rule:** among equal-cost corridors, the one whose two ends have the higher combined severity comes first; then the lower edge id.
- **Why severity:** high-severity debris is most likely to start a collision cascade (Kessler syndrome), so when cost gives no preference the network should reach it first.
- **It never costs extra:** cost is still the first key, so the forest is still minimum-cost.
- **Why edge id last:** edge ids are unique, so the order is *strict* (no two corridors compare equal). A strict order means the minimum spanning forest is **unique**, so tests can compare exact edge sets, and the answer is repeatable and auditable (D6, D22).
- **Visible in the example:** at cost 4, corridor 4 (severity sum 19) goes before 1 and 11 (sum 10 each); 1 goes before 11 on edge id.

### 4.4 DSU details

- **Union by rank:** attach the shorter tree under the taller one, so trees stay O(log n) tall.
- **Path compression:** after a find, point every node on the path straight at the root.
- **Together:** m operations take O(m·α(n)), where α is the inverse Ackermann function. α(n) ≤ 4 for any n that could exist in practice, so each operation is effectively constant time (Tarjan, 1975).
- **Iterative, not recursive:** path compression is written as a loop, so a chain of 100,000 nodes doesn't hit Python's recursion limit (there is a test for this).
- `union()` returns False when both ends are already in one set. That's exactly "this corridor would close a cycle".

### 4.5 Correctness (be ready to sketch these)

- **Cut property:** for any cut that some usable corridor crosses, the smallest crossing corridor (under our strict order) is in the minimum spanning forest. *Proof by exchange:* if the forest didn't contain it, adding it creates a cycle that crosses the cut at another, larger edge. Swapping the two gives a smaller forest, which is a contradiction.
- **Greedy-choice property:** every corridor Kruskal accepts is the smallest one crossing the cut between its endpoint's current DSU set and the rest. Every smaller corridor was either accepted already or lies inside one set. So by the cut property it's safe.
- **Optimal substructure:** after choosing the first edge e = (u, v), merging u and v (contraction) leaves a smaller instance whose MSF plus e is the MSF of the original. The DSU union *is* that contraction.
- **Disconnected graphs:** Kruskal rejects a corridor only when its ends are already connected, so the result has exactly the graph's components, with n − c edges for c components. It's a minimum spanning forest with no special case.

### 4.6 Complexity

| Step | Cost |
| --- | --- |
| Filter restricted corridors | O(m) |
| Sort | O(m log m) = **O(m log n)**, because m ≤ n² so log m ≤ 2 log n |
| DSU: n make-sets, ≤ 2m finds, ≤ n − 1 unions | O(m·α(n)) |
| Summary (components, reachable set) | O(n·α(n)) |
| **Total time** | **O(m log n)**, and the sort dominates |
| **Space** | O(n + m) |

**Measured:** time ≈ 0.19 µs × m·log₂n across 35 runs, R² = 0.988, which confirms the bound.

### 4.7 Worked example result

- **Forest cost 29:** Mission Control's tree costs 27 (corridors 9, 7, 6, 5, 4, 1, 11, 3) and an isolated tree costs 2 (corridor 15).
- **Unreachable:** Sat-India (9) and Sat-Juliet (10). Their only link, corridor 14, is restricted, and so is the cheap corridor 21 (cost 1). That corridor is the "cost vs safety" example: the cheapest route is forbidden.

---

## 5. Part A extension — local repair

### 5.1 Algorithm

For each newly restricted corridor e:

- **e is not in the forest:** do nothing. Deleting edges never makes another forest edge wrong.
- **e is in the forest:** remove it, which splits its tree into two sides. One BFS over tree edges finds one side, S. Scan Kruskal's *already sorted* list for the first usable corridor with exactly one end in S. That is the cheapest crossing corridor, so add it.
- **No crossing corridor:** the tree stays split, and the side without Mission Control is reported as newly unreachable (D9).

All three new restrictions are blocked *before* any repair, so a replacement can never be a corridor that is about to be removed.

### 5.2 Why it's correct

Removing e leaves two pieces that are each still minimum (deleting edges only removes paths, so the cycle property still holds for every remaining edge). Reconnecting them needs exactly one edge across the cut, and by the cut property the smallest crossing edge is correct. By induction over the three removals, the result equals a full Kruskal rerun on the fully restricted graph. **Tests check that the edge sets are identical**, not just the costs (150 random cases).

### 5.3 Complexity and speed-ups

- **Per removed tree corridor:** BFS O(n), plus a scan of the sorted list O(m) in the worst case, though it usually stops early. So r removals cost **O(r·(n + m))**, against **O(m log n)** for a rerun.
- **Speed-ups we made (D21, D29):**
  - Reuse the sorted order from the first run instead of re-sorting.
  - Stop at the first crossing corridor.
  - Use only one BFS per removal: every usable corridor already lies inside the old tree, so it crosses the cut exactly when one end is in S.
  - Skip blocked corridors during the scan instead of copying the list first.
- **The first version was slower than a rerun** (1.73 vs 1.37 ms). After these changes it's **1.5–2.5× faster** at every size.
- **Why not faster still:** both versions build the same output (components, reachable set), which takes 17 of the repair's 38 ms at n = 5,001. And Python's `sorted` runs in C, so Kruskal's log n factor is cheap. Without the shared output step the repair core is about 2.8× faster.

### 5.4 Worked example

| Restricted | In tree? | Replacement | Why |
| --- | --- | --- | --- |
| 12 | No | — | Nothing to repair |
| 4 (cost 4) | Yes | 16 (cost 5) | Ties with corridor 8 at cost 5; 16 has the higher severity sum (15 vs 9) |
| 3 (cost 5) | Yes | 10 (cost 6) | Cheapest usable corridor across the cut |

Mission Control's tree goes from 27 to 29 (27 − 4 + 5 − 5 + 6); the whole forest goes from 29 to 31. A full rerun gives exactly the same corridors.

---

## 6. Part B — multiple-knapsack dynamic programming

### 6.1 The problem

Choose x_ij ∈ {0, 1} (job i on craft j) to **maximise Σ v_i·x_ij** subject to:

- **Capacity:** Σ_i w_i·x_ij ≤ C_j for each craft j.
- **Each job at most once:** Σ_j x_ij ≤ 1 for each job i.

### 6.2 Why not just run a single knapsack per craft?

Because solving the craft one after another can be wrong. Example:

- **Craft:** A has capacity 10, B has capacity 5.
- **Jobs:** x (fuel 5, risk 10), y (fuel 5, risk 10), z (fuel 10, risk 15).

| Method | Plan | Risk |
| --- | --- | --- |
| Craft by craft | A's best alone is x + y (20 > 15). B then gets nothing, because z needs 10 fuel. | **20** |
| Optimal | z on A, x on B | **25** |

The jobs have to be decided **jointly** for all craft. Hence a single DP over all craft at once.

### 6.3 State, recurrence, base case

- **State:** after deciding jobs 1..i, the vector r = (r_1, …, r_k) of fuel *left* on each craft.
- **f(i, r):** the most risk removable with jobs 1..i that leaves exactly fuel r.
- **Base case:** f(0, C) = 0, and f(0, anything else) = −∞.
- **Recurrence:** f(i, r) = max( f(i−1, r) [skip job i], max over j of f(i−1, r + w_i·e_j) + v_i [put job i on craft j, if it fits] ).
- **Answer:** max over r of f(N, r). Ties go to the plan with the most fuel left.

Each job is decided **once**, either skipped or put on exactly one craft. So "no job on two craft" holds by construction, not by a check.

### 6.4 Why it's DP (both properties)

- **Optimal substructure:** in an optimal plan for jobs 1..i that ends at state r, the decisions for jobs 1..i−1 must be optimal for the state they reach. Otherwise you could swap in a better prefix and beat the optimum (cut-and-paste argument).
- **Overlapping subproblems:** different decision sequences reach the same fuel vector. For example, "job 1 on A, skip job 2" and "skip job 1, job 2 on A" both leave the same state if both jobs need 3 fuel. The DP keeps only the best value per state, which is where the saving over brute force comes from.

### 6.5 Implementation tricks

- **Mixed-radix packing:** the vector (r_1, r_2, r_3) is packed into one integer, s = r_1 + r_2·(C_1+1) + r_3·(C_1+1)(C_2+1). That makes it one fast dictionary key.
- **Only reached states are stored** (a dict per layer, not a full table) (D2). In the benchmarks only 24–72% of the possible states are ever reached.
- **Two layers of values** (current and next), plus **one byte per state per job** recording the choice (0 = skip, j = craft j). Backtracking walks back from the best final state in O(N).
- **Oversized jobs** (heavier than every craft) are removed before the DP. They could never be placed, so this doesn't change the optimum (requirement B4).
- **Over-demand** (requirement B3) needs no special case: the DP maximises over every feasible subset, so it always returns the best partial plan.

### 6.6 Complexity

| | Bound |
| --- | --- |
| States per layer | ≤ ∏_j (C_j + 1) |
| Transitions per state | k + 1 (skip, or one of k craft) |
| **Time** | **O(N · k · ∏(C_j + 1))** |
| **Space** | O(N · ∏(C_j + 1)) bytes for backtracking, about 4 MB at the limits |
| In terms of total capacity C = ΣC_j | ∏(C_j + 1) ≤ (C/k + 1)^k by AM–GM, so O(N·k·(C/k + 1)^k) |

- **Pseudo-polynomial:** the running time is polynomial in N and in the capacity *values*, but exponential in the *number of bits* of the capacities, and exponential in k. That's why D2 limits the input to **k ≤ 3, C_j ≤ 50, N ≤ 30**: 51³ ≈ 133k states per job, at most about 12 million steps, which takes **3.3 s at worst**.
- **Measured:** time against the bound has a log-log slope of **0.96**, so time grows in proportion to the bound, as predicted.

### 6.7 Brute force, for comparison

Try every job → {none, craft 1..k}: **(k+1)^N** assignments. With 30 jobs and 3 craft that's 4³⁰ ≈ 1.2 × 10¹⁸, about **365 years** at 10⁸ checks per second, against about 12 million DP steps. Brute force is used only as a **test oracle** for N ≤ 8 (D14).

### 6.8 Worked example

- **Jobs removed before the DP:** jobs 9 and 10 (their objects are unreachable) and job 11 (25 fuel, but the biggest craft holds 20).
- **Over-demand:** the remaining 8 jobs need 65 fuel against the fleet's 45.
- **DP result:** it explores 1,665 states and returns **315 risk**:

| Craft | Jobs | Fuel used | Risk |
| --- | --- | --- | --- |
| Sweeper-1 | 1 + 5 | 20 | 165 |
| Sweeper-2 | 2 | 14 | 90 |
| Sweeper-3 | 3 + 7 | 10 | 60 |

- **Brute force agrees:** all 4⁸ assignments confirm 315.
- **The optimum isn't unique:** jobs 3 + 8 on Sweeper-2 and 4 + 7 on Sweeper-3 also give 315. So the tests check the *value*, not the exact assignment.

---

## 7. Part C — integration and sensitivity

- **Integration:** run Part A. If extra restrictions are given, use the *repaired* forest's reachable set (D23), because a craft must not be sent to an object the new restrictions have cut off. Keep only jobs whose object is reachable, then run Part B.
- **Sensitivity test:** remove the 2 highest-severity objects (ties go to the lower id, D24), together with their corridors and jobs, then rerun everything.
  - It runs on the **base** network, without the repair scenario (D25). With both changes at once, Mission Control loses every corridor, every object becomes unreachable, and the effect of each change is hidden. One change at a time.

| Measure | Baseline | Without Sat-Alpha & RB-Bravo | Change |
| --- | --- | --- | --- |
| Forest cost | 29 | 26 | −3 |
| Mission Control tree cost | 27 | 24 | −3 |
| Reachable objects | 8 | 6 | −2 |
| Jobs loaded | 5 | 6 | +1 |
| Total risk removed | 315 | 250 | −65 |

- **Greedy side:** the network gets cheaper, but by less than the removed corridors cost. Kruskal reroutes through dearer corridors 8 and 10. No object becomes unreachable, so the network is robust to losing these two.
- **DP side:** the two removed objects carried the most valuable jobs (95 and 90). The freed fuel fits 6 smaller jobs instead of 5, but total risk drops by 65.
- **Planning lesson:** the first mission should target the high-severity objects, which is what the tie-break already favours.

---

## 8. Bonus — NP-hardness and the greedy approximation

### 8.1 Why an approximation is needed: fleet loading is NP-hard

- **Weakly NP-hard even for one craft.** Reduce from Subset Sum. Given numbers a_i and target T, make one craft of capacity T and one job per number with fuel = risk = a_i. Removing risk T is possible exactly when a subset sums to T.
- **Strongly NP-hard when k is part of the input.** Reduce from Bin Packing. Given items and k bins of size B, make k craft of capacity B and one job per item with fuel = size and risk = 1. Loading all jobs is possible exactly when the items fit into k bins.
- **Consequence:** no polynomial algorithm exists unless P = NP, and for general k not even a pseudo-polynomial one. Our DP is the best possible kind (pseudo-polynomial for fixed small k). At 10 craft of capacity 500 it would need 501¹⁰ ≈ 10²⁷ states.

### 8.2 The algorithm (`approx.py`)

1. Remove oversized jobs.
2. Sort jobs by **risk per unit of fuel**, highest first (exact fractions, so ties are exact, D37).
3. Put each job on the craft with the **least fuel left that still fits it** (best fit, which keeps big craft free for big jobs).
4. **Rescue step:** if the single highest-risk job alone beats the whole greedy plan, return that instead.

**Time O(N log N + N·k), space O(N + k).** It doesn't depend on the capacities at all.

### 8.3 Guarantee: ½ of the optimum for one craft

Let jobs 1..p be the density-ordered prefix that fits, and job p+1 the first that doesn't.

- The fractional (LP) optimum takes 1..p whole plus part of job p+1. So OPT ≤ risk(1..p) + risk(p+1).
- Greedy ≥ risk(1..p), and the rescue ≥ risk(p+1).
- So **max(greedy, rescue) ≥ OPT/2.** ∎

**The rescue is essential.** Take one craft of capacity 10 and jobs (fuel 1, risk 2) and (fuel 10, risk 10). Without the rescue the density order takes only the first job and gets 2 instead of 10, and scaling the numbers makes the ratio as bad as you like.

### 8.4 More than one craft: a certificate instead of a claim

We don't claim a fixed ratio for k ≥ 2. Instead every run computes an **upper bound**: pool all fuel into one tank and fill it by density, allowing the last job to be split. Every real plan fits this relaxation, so OPT ≤ bound. Therefore **greedy ÷ bound is a proven lower bound on greedy ÷ OPT** for that instance, even when the DP can't run.

### 8.5 Results

- **Worked example:** greedy 295 vs DP 315 (93.7%), about 17× faster. The upper bound is 330, so greedy is certified within 89.4% without running the DP.
  - **Why greedy loses here:** best fit puts Frag-Echo (8 fuel) on Sweeper-3 and Sat-Alpha (12) on Sweeper-2, stranding 2 and 3 fuel there. Small high-density jobs then fill Sweeper-1, so no craft has the 14 fuel RB-Bravo's job (risk 90) needs. The DP gives up Frag-Delta (35) to fit RB-Bravo; a one-pass greedy can't undo a choice.
- **600 random instances:** medians of 100% (1 craft), 97.4% (2) and 94.6% (3) of the optimum. The worst case was 72.5%, still far above the 50% floor.
- **Speed:** with 2 craft at capacity 150, the DP takes 362 ms and greedy 0.19 ms.
- **Scale:** on 10 craft with 100,000 jobs, greedy takes 3 s and equals the upper bound, so it's provably optimal there. With many small jobs, the leftover fuel is tiny compared with the total.
- **When it's used (D36):** the DP stays the default because it's optimal. `--method auto` and the GUI switch to greedy when ∏(C_j + 1) > 2 million.

---

## 9. Testing, interface and extras

### 9.1 How we know it's right (88 tests)

| Check | Independent oracle |
| --- | --- |
| Kruskal cost | **networkx** MST on the sample, the 200-object set, the disconnected set and 150 random Hypothesis graphs |
| Tie-break | A hand-made graph where severity decides the tree |
| Local repair | Identical *edge set* to a full rerun on 150 random cases |
| DP | **Brute force** on 200 random cases; every plan checked for feasibility |
| Greedy | Never above the DP or the upper bound; at least ½ of brute force for one craft (300 cases each) |
| Worked example | Hand-computed **EXPECTED.md** |
| Edge cases (the brief asks for 3) | Disconnected graph, over-demand, oversized job; also no jobs, no craft, isolated Mission Control |
| Input validation | 23 malformed-CSV tests; all problems reported at once |
| GUI | Streamlit `AppTest` runs the app headless: every dataset, the solver switch, the animation, the benchmark |

**Why property-based tests:** Hypothesis generates random graphs (2–60 nodes, up to 4 islands, random restrictions) and random job sets, which finds cases we wouldn't think of by hand.

### 9.2 GUI features

| Tab / feature | What it shows | Why |
| --- | --- | --- |
| Network | Forest figure: Mission Control tree blue, isolated trees orange, repair additions green, restricted red dotted | Visual check of Part A |
| Kruskal step by step (O1) | Each corridor accepted / rejected (cycle) / skipped (restricted), with trees left and cost so far | Demonstrates the greedy choice and the DSU live |
| Part A, Repair, Part B, Sensitivity | Result tables and headline numbers | The brief's required outputs |
| Part B, bonus section | DP vs greedy vs upper bound | Shows the bonus trade-off |
| What-if editing (O2) | Edit costs, restrictions, capacities, fuel, risk or severity; every tab updates and a comparison table appears | Explore "what if this corridor floods?" live. Edits go through the same loader checks as uploaded files |
| CSV export (O3) | Download any table, or all as a zip; `--export` in the CLI | Results can be reused in Excel or the report |
| Benchmarks (O4) | Report charts, plus a live quick benchmark | Shows the complexity trends during a demo |

---

## 10. Cheat sheet — formulas and numbers

### Complexity

| Algorithm | Time | Space |
| --- | --- | --- |
| DSU operation | O(α(n)) amortised, effectively constant | O(n) |
| Kruskal | **O(m log n)** | O(n + m) |
| Local repair, r removals | **O(r·(n + m))** | O(n + m) |
| Multiple-knapsack DP | **O(N·k·∏(C_j + 1))**, pseudo-polynomial | O(N·∏(C_j + 1)) |
| Backtracking | O(N) | — |
| Brute force | O((k + 1)^N · N) | O(N) |
| Greedy approximation | **O(N log N + N·k)** | O(N + k) |
| Upper bound | O(N log N) | O(N) |

### Numbers to remember

| Fact | Value |
| --- | --- |
| Worked example | 10 debris objects + Mission Control, 21 corridors (3 restricted: 14, 17, 21), 3 craft (20/15/10), 11 jobs |
| Forest cost / Mission Control tree | **29 / 27** |
| Unreachable | Sat-India (9), Sat-Juliet (10) |
| Repair scenario | Restrict 4, 3, 12 → replacements 16 and 10; forest 31, MC tree 29 |
| Repair speed-up | 1.5–2.5× (repair core alone ~2.8×) |
| Part B | 315 risk, 5 jobs, 44 of 45 fuel, 1,665 DP states |
| Greedy on the example | 295 (93.7%), bound 330 |
| Sensitivity | MC tree 27 → 24, risk 315 → 250, jobs 5 → 6 |
| Kruskal fit | 0.19 µs × m·log₂n, R² = 0.988 |
| DP slope / worst case | 0.96 / 3.3 s at 3 craft × 50 fuel |
| Limits (D2) | ≤ 200 debris, ≤ 3 craft, capacity ≤ 50, ≤ 30 jobs |
| Brute force at N = 30 | 4³⁰ ≈ 1.2 × 10¹⁸ ≈ 365 years |
| Tests | 88, all passing |

---

## 11. Likely viva questions with answers

### General

**Q: Why these two paradigms?**
A: The network problem has the greedy-choice property (the cut property), so greedy is optimal and fast. Fleet loading doesn't: a locally best job can block a better combination, as the worked example shows. But it has optimal substructure and overlapping subproblems, so DP is exact.

**Q: Where is the conflict between requirements?**
A: Five main ones:
- *Cost vs coverage:* minimise cost only over what's reachable, and name what isn't.
- *Cost vs safety:* restricted corridors are never used, even when cheapest (corridor 21 costs 1).
- *Equal cost vs priority:* severity tie-break.
- *Speed vs recomputation:* local repair.
- *Optimality vs running time:* DP with limits, greedy beyond them.

**Q: What would you do differently with more time?**
A: Three things:
- Time-dependent corridor costs (real orbital transfers change with phasing).
- Route planning in Part B, since job fuel currently ignores visit order.
- A compiled implementation, which would show the repair's asymptotic advantage more clearly.

### Part A

**Q: Does Kruskal work with negative or zero costs?**
A: Yes. MST algorithms only compare weights and never add them along a path, so negative weights are fine (unlike Dijkstra). Our loader requires cost ≥ 0 because negative fuel makes no physical sense.

**Q: What if two corridors join the same pair of objects?**
A: Kruskal handles parallel edges naturally: the cheaper one is taken first and the other is rejected as a cycle.

**Q: Why is your MST unique?**
A: The sort key ends with the unique edge id, so no two corridors compare equal. With a strict order the minimum spanning forest is unique, and the tests compare exact edge sets.

**Q: What is α(n)?**
A: The inverse Ackermann function. It grows so slowly that it is at most 4 for any input that could physically exist, so DSU operations are effectively constant time.

**Q: Why stop at n − 1 edges?**
A: A spanning tree on n nodes has exactly n − 1 edges, so once there are n − 1 every remaining corridor would close a cycle. If the graph is disconnected Kruskal never reaches n − 1 and simply runs through the list.

**Q: Why not Borůvka?**
A: Borůvka is also O(m log n) and parallelises well, but it doesn't give a single global order for the severity tie-break or a sorted list for the repair to reuse.

**Q: How do you find unreachable objects?**
A: After Kruskal, the DSU groups objects into components. Everything outside Mission Control's component is unreachable and is reported by name.

### Repair

**Q: Why is the cheapest crossing corridor the right replacement?**
A: The cut property. After removing the tree corridor, any spanning forest must cross that cut to reconnect the two sides, and the smallest crossing corridor is always in the minimum one.

**Q: Why block all three corridors before repairing any?**
A: Otherwise the repair for corridor 4 could pick a replacement that is about to be restricted next.

**Q: Your repair is only ~2× faster. Is it worth it?**
A: Asymptotically it's O(r(n + m)) against O(m log n). In Python both share the same output-building step and the sort runs in C, which narrows the gap. The repair core alone is about 2.8× faster, and the result is guaranteed identical.

### Part B

**Q: Why not use the fractional (greedy) knapsack?**
A: Jobs can't be split, since you either remove a piece of debris or you don't. Greedy by ratio is optimal only for the fractional version; for 0/1 it can be arbitrarily bad without the rescue step.

**Q: Why is the DP "pseudo-polynomial" and not polynomial?**
A: Its time depends on the capacity *values* C_j. Writing C takes only log C bits, so the time is exponential in the input size. Doubling the bits of the capacity squares the work.

**Q: How do you guarantee a job isn't put on two craft?**
A: Each job is processed once in the DP, with options "skip" or "craft j". There's no transition that uses it twice.

**Q: What does the DP do if total demand exceeds capacity?**
A: Nothing special. It maximises over every feasible subset, so it returns the best partial plan and lists the jobs left out.

**Q: How do you recover the assignment, not just the value?**
A: For each job we store one byte per state recording which option produced it. Starting from the best final state, we walk back job by job, adding the fuel back. That takes O(N).

**Q: Why the limits k ≤ 3 and C ≤ 50?**
A: The state count is ∏(C_j + 1). At 3 × 50 that's 133k states per job and about 3 s at worst. At capacity 100 it would be about 1M states per job.

**Q: Is the optimum unique?**
A: Not in the worked example: two different plans give 315. We break ties by most fuel left, and the tests check the value.

### Bonus

**Q: Prove the problem is NP-hard.**
A: Subset Sum reduces to the one-craft version: set fuel = risk = each number and capacity = the target. Bin Packing reduces to the multi-craft version, which makes it strongly NP-hard.

**Q: What is the approximation ratio?**
A: ½ for one craft, proven. For more craft we don't claim a ratio; each run reports a proven upper bound instead, so the quality is certified per instance.

**Q: Why is the rescue step needed?**
A: Without it, one small high-ratio job can fill the craft so that a huge-value job no longer fits. With capacity 10, jobs (1, 2) and (10, 10) give 2 instead of 10.

**Q: Isn't there a better approximation?**
A: Yes: Chekuri and Khanna give a PTAS (within 1 − ε for any ε), but its running time grows very fast as ε shrinks. Ours is simple, very fast, and certified by the bound.

### Implementation and testing

**Q: How do you know your Kruskal is right?**
A: It matches networkx's MST cost on hundreds of random graphs, the edge sets match a hand calculation, and the repair matches a full rerun edge for edge.

**Q: How do you know the DP is optimal?**
A: It matches exhaustive brute force on 200 random instances, and every returned plan is checked for feasibility.

**Q: Why write your own algorithms instead of using networkx?**
A: The course assesses the algorithms themselves. networkx is used only in tests, as an independent judge.

**Q: Are the graphs drawn again on every click?**
A: No. The network figure is a matplotlib PNG drawn on the server and cached by Streamlit, keyed on the input data and the selected restrictions. It's redrawn only when those change. Animation frames are cached one per step. The quick-benchmark chart and the tables are drawn in the browser.

---

## 12. Suggested split for presenting

| Member | Topics |
| --- | --- |
| Person 1 | Pitch, scenario mapping, system design, GUI demo (Sections 1–3, 9.2) |
| Person 2 | Part A: Kruskal, DSU, tie-break, proofs, complexity (Section 4) |
| Person 3 | Repair and Part C: local repair, integration, sensitivity (Sections 5, 7) |
| Person 4 | Part B and bonus: DP, complexity, brute force, NP-hardness, greedy (Sections 6, 8) |

Everyone should know Section 10 by heart and be able to answer the general questions in Section 11.

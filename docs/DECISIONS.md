# DebrisSweep — Decision Log

Last updated: 2026-11-08 · Deadline: **2026-11-15**

Each decision has a choice and a reason. Add new ones at the bottom with the next ID. If a decision is reversed, keep its row and add a new row that replaces it ("Replaces D#").

## Scope

15 must-have features and 4 optional ones. The must-haves cover everything the proposal promises plus the GUI. Optional features start only after all must-haves pass their tests (D16).

### Must-have (15)

| # | Feature | Part |
| --- | --- | --- |
| M1 | Load and validate 4 CSVs (objects, corridors, craft, jobs) | Data |
| M2 | Sample datasets + seeded generator (worked example, disconnected case, 200-object stress set) | Data |
| M3 | Drop restricted corridors before Part A | A |
| M4 | Kruskal + DSU: MST, or a minimum spanning forest when disconnected | A |
| M5 | Tie-break: higher combined severity, then lower edge id | A |
| M6 | Report unreachable objects by name, forest edges, total cost | A |
| M7 | Local repair after 3 extra restrictions, compared with full recompute | A |
| M8 | Multiple-knapsack DP over (job, fuel left per craft) | B |
| M9 | Backtracking: job-to-craft assignment and fuel used per craft | B |
| M10 | Oversized-job filter and best partial plan on over-demand | B |
| M11 | Integration: only reachable objects' jobs go to Part B | C |
| M12 | Worked example + sensitivity test (drop 2 highest-severity objects) | C |
| M13 | Tests: pytest edge cases, Hypothesis, networkx and brute-force cross-checks | QA |
| M14 | Proofs (greedy-choice, optimal substructure), complexity, benchmark charts, network figure | Analysis |
| M15 | Streamlit GUI: load data, run A–C, show results tables and the network figure | GUI |

### Optional (4) and bonus (1)

| # | Feature | Why it's optional |
| --- | --- | --- |
| O1 | Step-by-step Kruskal animation in the GUI | Good for the demo, not graded by the proposal |
| O2 | What-if editing in the GUI: toggle corridors or craft and re-run live | Builds on M15; nice to have |
| O3 | Export results to CSV | Results tables already appear in the GUI and the report |
| O4 | Benchmark page in the GUI | Charts already go in the report via M14 |
| B1 | Bonus: NP-hardness proof and a greedy approximation for Part B, compared with the DP | Bonus credit in the brief (Part D) and rubric (WP5); not required |

## Decisions

| ID | Topic | Decision | Why |
| --- | --- | --- | --- |
| D1 | Job data | Add a 4th file, `jobs.csv`: job id, object id, fuel cost, risk value. | The proposal treats jobs as their own input with fixed fuel and risk. A separate file keeps Part B testable without Part A, and Part C joins on object id. |
| D2 | DP size limits | At most 3 craft, each with capacity of at most 50 fuel units, and at most 30 jobs. The DP stores only the states it reaches (a dictionary, not a full table). | The state count grows as ∏(C_j + 1): 51³ ≈ 133k states per job, about 16M steps at most, which runs in seconds in Python. Capacity 100 would mean about 1M states per job and slow runs. |
| D3 | Fuel units | Every cost, capacity and fuel value is a whole number. | The DP indexes by fuel left, and the proposal already says capacities are integers. |
| D4 | Mission Control | Row with id 0 in `objects.csv`, named "Mission Control", with severity 0 and mass 0. | One graph and one id space keep Kruskal and the reachability check simple. Severity 0 means it never wins a tie-break. |
| D5 | Data files | We write the sample files ourselves: a hand-made 8–10 object worked example, a disconnected case, and a seeded generator for random sets up to 200 objects. | No data exists yet. The hand-made example can be checked on paper for the report, and the seeded generator makes benchmarks and Hypothesis runs repeatable. |
| D6 | Tie-break | Sort corridors by (cost, −(severity u + severity v), edge id). | This is the rule in the proposal, and it gives one fixed answer, so tests and networkx cross-checks compare the same tree. |
| D7 | DSU | Union by rank with path compression. | Each operation then costs almost nothing, so Kruskal stays at O(m log n), with sorting as the slowest step. |
| D8 | Repair test: which corridors | The worked example names 3 fixed corridors in `scenario.json`, and at least one is a tree edge. Benchmarks pick 3 at random with a seed. | Fixed corridors make the report repeatable and can be checked by hand. Random ones with a seed test the general case. A non-tree corridor needs no repair, so at least one tree edge makes the test meaningful. |
| D9 | Repair: no replacement edge | If no corridor crosses the cut, the component splits. The newly unreachable objects are reported, and the result counts as a valid forest. | This matches the proposal's rule: a disconnected network becomes a forest and the program never fails. |
| D10 | Repair: comparison | Report total cost and run time for local repair and for a full rerun; the two costs must be equal. | This shows the repair is both correct and faster, which is what the proposal promises. |
| D11 | Interface | Streamlit GUI on top of a plain-Python core that also runs from the command line. | Streamlit gives file upload, tables and matplotlib figures in about 200 lines, so it fits the 1-week deadline. Tkinter would need far more layout code. The core and tests never import the GUI, so if the GUI breaks, the algorithms are still safe. |
| D12 | Stack addition | Add `streamlit` to the stack. Everything else stays as in the proposal. | It is the only new dependency, and the GUI needs it. |
| D13 | Python version | Python 3.11 or newer. | It is faster, gives clearer error messages, and supports all the libraries we use. |
| D14 | Testing Part B | Check the DP against a brute-force search that tries every job-to-craft assignment, for up to 8 jobs and 3 craft. | networkx has no multiple-knapsack solver. Brute force (4⁸ = 65k cases) gives the exact best answer. |
| D15 | Team split | Not split by person. The team works through the phases in order on one shared tracker. | This is the team's call. It keeps all 4 members on the same phase and avoids pieces that don't fit together. |
| D16 | Scope rule | Optional features (O1–O4) start only after all 15 must-haves pass their tests. | With 1 week left, an unfinished extra must not put a promised feature at risk. |
| D17 | Where decisions live | This log and the tracker are kept as `docs/DECISIONS.md` and `docs/TRACKER.md` in the repo, not as online docs. | Decisions are versioned in the commit history next to the code they shape. |
| D18 | Module name | The CSV loader module is `loader.py`, not `io.py`. | `io` is a standard-library module name; reusing it causes confusing imports. |
| D19 | Edge ids | `edge_id` is an integer column. | The tie-break sorts by edge id; strings would sort "10" before "2". |
| D20 | Worked-example oracle | `data/sample/EXPECTED.md` holds hand-computed results, and a test checks them with networkx. | Tests need a known right answer, and the report needs a worked example checked by hand. |
| D21 | Repair speed | Repair reuses the sorted corridor list from the first Kruskal run, stops at the first corridor that crosses the cut, and runs only one BFS per removed edge. | The first version scanned every corridor and ran 3 BFS passes per removal, which made it slower than a full rerun (1.73 vs 1.37 ms on `stress200`). After the change it takes 1.00 vs 1.32 ms, with an identical forest. Keeping the sorted list is fair, because a real system keeps it from the first run. |
| D22 | Unique forest | The D6 sort key is a strict total order, because edge ids are unique. So the minimum forest is unique, and the tests compare edge sets, not just costs. | This is a stronger check: local repair must return exactly the same edges as a full rerun. |
| D23 | Part C after repair | When extra restrictions are given, Part B uses reachability from the repaired forest. | The craft must not be sent to objects that the new restrictions have cut off. |
| D24 | Picking the top 2 | The 2 highest-severity debris objects; ties go to the lower id. Mission Control is never picked. | The proposal names the test but not a tie rule; this makes the choice fixed and repeatable. |
| D25 | Severity test baseline | The severity test runs on the base network, without the repair scenario's 3 extra restrictions. | One change at a time. With both changes the sample's Mission Control loses every link (edge 3 is restricted and objects 1, 2 are gone), so all objects become unreachable and the comparison shows nothing about the removal itself. |
| D26 | Figure layout | A force-directed layout written with numpy, with a fixed seed and Mission Control pinned at the centre. | The first layout placed objects by inclination and altitude, which overlapped nodes and stacked corridors on top of each other. numpy already comes with matplotlib, so this adds no dependency, and networkx stays test-only as the proposal says. |
| D27 | GUI testing | Smoke-test the Streamlit app headlessly with `streamlit.testing.v1.AppTest`. | It checks that the GUI loads every dataset and shows the right headline numbers, with no browser and no manual clicking. |
| D28 | GUI defaults | For the worked example, the GUI pre-selects the 3 corridors from `scenario.json` and turns the sensitivity test on. | The demo then shows every feature as soon as it opens. |
| D29 | Repair: lazy filter | Blocked corridors are skipped during the scan instead of being filtered into a new list first. | Copying the full sorted list cost O(m) on every repair. Removing the copy took the speed-up from 1.2–2.0× to 1.5–2.5× (see ANALYSIS.md section 4.2). |
| D30 | Benchmark range | Repair benchmarks run up to n = 5,001, past the 200-object CEP limit. Correctness tests stay within the limits. | At 200 objects every run takes about 1 ms, so the trend can't be seen. The bigger sizes are clearly labelled as beyond the spec. |
| D31 | Chart style | Static matplotlib PNGs for the report, using the first 3 slots of the reference palette (blue, orange, aqua). One y-axis per chart, a legend and end labels on every chart, and a CSV of the data next to each PNG. | These 3 slots pass the colourblind-safety check. The CSV gives every chart a table view. The repair chart uses linear axes, because a log x-axis made linear growth look exponential. |
| D32 | Brief compliance: dataset size | The worked example gets 4 more corridors (21 in total): 3 expensive ones and 1 cheap restricted one (3–10, cost 1). | The CEP brief asks for at least 10 villages and 20 roads, and the sample had 17. The new corridors were chosen so the forest, repair and sensitivity results stay the same, so earlier hand checks remain valid. |
| D33 | Report voice | The report is written in the third person ("the system", "this report"). | This is the standard register for a formal engineering report, and it avoids switching between "I" (the proposal) and "we". |
| D34 | Report format | Word (.docx), with figures embedded. | The team can all edit it, it fits the NED title-page fields, and it exports to PDF for submission. |
| D35 | Bonus algorithm | Greedy by risk per unit of fuel, best-fit craft, and a rescue that keeps the single highest-risk job if that alone is better. Each run also reports a fractional upper bound with all fuel pooled. | It is the textbook approximation for knapsack: with the rescue it is proven to reach at least ½ of the optimum for one craft, and without it the ratio can be arbitrarily bad. Best fit keeps big craft free for big jobs. The upper bound gives a proven quality figure for each instance even where the DP cannot run, so no unproven ratio is claimed for 2+ craft. |
| D36 | When greedy replaces the DP | The DP stays the default. `--method auto` and the GUI switch to greedy when ∏(C_j + 1) > 2,000,000. Asking for the DP above that also falls back to greedy in the GUI, with a warning. | The DP is optimal, so it should be used wherever it is fast. 2 M is about 15× the D2 worst case (51³ ≈ 133k) and still takes seconds per job. |
| D37 | Exact ratio maths | The greedy sorts with exact fractions (`Fraction(risk, fuel)`), not floats. | Equal ratios such as 2/4 and 3/6 must tie exactly, so the tie-break, and therefore the plan, is the same on every machine. |
| D38 | Animation (O1) | A separate `kruskal_trace()` records every step: accepted, rejected (cycle) or skipped (restricted). The GUI draws one frame per step, with a slider, Back/Next buttons and Play. | Keeping the trace out of `kruskal()` leaves the timed algorithm unchanged. A test checks that the trace accepts exactly the edges `kruskal()` returns. Play shows at most about 60 frames, so the 200-object set still plays in under a minute. |
| D39 | What-if editing (O2) | Editable tables for corridor cost and restriction, craft capacity, job fuel and risk, and object severity. Ids and endpoints stay fixed. Edited tables are turned back into CSV text and go through the normal loader. Every tab uses the edited data, and the What-if tab compares it with the original. | Re-using the loader means an edit is checked by the same rules as an uploaded file, with the same error messages. Fixed ids keep the original-vs-edited comparison meaningful. |
| D40 | Export (O3) | One shared function builds every result table from the existing row builders. The CLI writes them with `--export FOLDER`; the GUI has a download button under each table and a zip of all of them. Files are UTF-8 with a BOM. | Exports always match what is on screen. The BOM makes Excel show the arrows and dashes correctly. |
| D41 | Benchmark page (O4) | The GUI shows the report's benchmark charts with their data, plus a quick benchmark (a few seconds) with size sliders. | The full benchmark takes minutes and must not change the report's numbers. The quick one lets a demo show the trends live. |
| D42 | Bonus benchmark | Only the new approximation benchmark was run. The Kruskal, repair and DP charts were not regenerated. | Re-running them would change the timings the report quotes, for no gain. |

## Schedule

Core algorithms are finished by Day 3 so Days 6–7 are left for the analysis and the report.

| Day | Date | Phases | Done when |
| --- | --- | --- | --- |
| 1 | Mon 9 Nov | 0 Setup, 1 Data layer | Repo set up, 4 CSV formats fixed, sample files and generator committed |
| 2 | Tue 10 Nov | 2 Part A, 4 Part B (start) | Kruskal tests pass and match networkx; first DP version runs |
| 3 | Wed 11 Nov | 3 Repair, 4 Part B (finish) | Repair cost matches full rerun; DP matches brute force |
| 4 | Thu 12 Nov | 5 Part C + CLI | Worked example and sensitivity test print the correct output |
| 5 | Fri 13 Nov | GUI (M15) | Streamlit app loads CSVs and shows results for Parts A–C |
| 6 | Sat 14 Nov | 6 Analysis | Proofs written, benchmark charts and network figure made |
| 7 | Sun 15 Nov | 7 Report + slides | Report and slides submitted; any leftover time goes to optional features |

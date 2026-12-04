# DebrisSweep

Space-debris removal planner for the DAA CEP.

- **Part A (greedy):** Kruskal + disjoint-set union finds the cheapest corridor network from Mission Control. It returns a spanning forest when the network is split, and lists the objects that can't be reached.
- **Part B (DP):** multiple-knapsack DP loads removal jobs onto fuel-limited craft to remove the most collision risk.
- **Part C (integration):** only jobs on reachable objects are loaded.
- **Bonus (approximation):** fleet loading is NP-hard, so a greedy loader (risk per fuel, best fit, single-job rescue) handles fleets too big for the DP. It is at least ½ of the optimum for one craft, and every run reports a proven upper bound.
- **Extras:** step-by-step Kruskal animation, what-if editing, CSV export and a benchmark page in the GUI.

Team: Hamza Hamid (CT-24237), Aliza Ayaz (CT-24219), Mishaal Khan (CT-24208), Fatima Azfar (CT-24201).

## Key documents

- [Viva preparation guide](docs/VIVA.md): everything we built, why, the algorithm analysis and likely questions with answers
- [How to run](docs/HOW_TO_RUN.md): setup, GUI, command line, troubleshooting
- [CEP report (PDF)](docs/report/DebrisSweep_CEP_Report.pdf) and [editable Word version](docs/report/DebrisSweep_CEP_Report.docx)
- [Analysis and proofs](docs/ANALYSIS.md), [decision log](docs/DECISIONS.md), [tracker](docs/TRACKER.md)

## Setup

Step-by-step guide with troubleshooting: [docs/HOW_TO_RUN.md](docs/HOW_TO_RUN.md).

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
pytest
```

## Run

```bash
streamlit run app/app.py                                   # GUI
python main.py --data data/sample --scenario data/sample/scenario.json --sensitivity
python main.py --data data/stress200 --figure output/network.png
python main.py --data data/sample --method both --export output/results   # DP vs greedy, save CSVs
python -m debrissweep.generator --objects 50 --seed 3 --out data/my_set
```

## Layout

| Path | Contents |
| --- | --- |
| `debrissweep/` | Core algorithms (pure Python, no GUI imports) |
| `app/` | Streamlit GUI (`app.py`) and what-if helpers (`whatif.py`) |
| `tests/` | pytest + Hypothesis tests |
| `data/sample/` | Worked-example CSVs, `scenario.json`, hand-computed `EXPECTED.md` |
| `docs/report/` | CEP report ([docx](docs/report/DebrisSweep_CEP_Report.docx), [pdf](docs/report/DebrisSweep_CEP_Report.pdf)) |
| `docs/` | Proposal, [decision log](docs/DECISIONS.md), [tracker](docs/TRACKER.md), [analysis + proofs](docs/ANALYSIS.md), benchmark figures |
| `benchmarks/` | `run_benchmarks.py` (writes `docs/figures/`), `make_block_diagram.py` |

## Input files

| File | Columns |
| --- | --- |
| `objects.csv` | id, name, altitude_km, inclination_deg, mass_kg, severity (Mission Control = id 0) |
| `corridors.csv` | edge_id, u, v, cost, restricted (0/1) |
| `craft.csv` | craft_id, name, capacity |
| `jobs.csv` | job_id, object_id, fuel_cost, risk |

# How to run DebrisSweep

This guide takes you from a fresh clone to a running GUI. Commands are for **Windows PowerShell**; macOS/Linux differences are noted.

## 1. What you need

| Tool | Version | Check with |
| --- | --- | --- |
| Python | 3.11 or newer (we use 3.12) | `python --version` |
| Git | any recent | `git --version` |

No database, server or API key is needed. Everything runs locally.

## 2. Get the code

```powershell
git clone https://github.com/Syeda-Aliza-Ayaz/debrissweep.git
cd debrissweep
```

The repo is private, so ask Aliza to add your GitHub account first.

## 3. Set up a virtual environment (once)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Your prompt now starts with `(.venv)`. Activate it again in every new terminal before running anything.

If PowerShell says *"running scripts is disabled on this system"*, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 4. Check that it works

```powershell
pytest
```

All tests should pass (about a minute; the randomised Hypothesis tests take most of that).

## 5. Run the GUI

```powershell
streamlit run app/app.py
```

A browser tab opens at <http://localhost:8501>. Stop the app with **Ctrl+C** in the terminal.

**Using it:**

1. **Sidebar → Dataset:** pick *Worked example*, *Disconnected network*, *Stress test (200 objects)*, or *Upload my own CSVs*.
2. **Sidebar → Enforce size limits:** on by default. Turn off for big uploaded datasets (the DP may get slow).
3. **Sidebar → Restrict more corridors (repair test):** the corridors closed for the repair test. For the worked example, corridors 4, 3 and 12 from `scenario.json` are pre-selected.
4. **Sidebar → Part B solver:** *Exact DP (optimal)*, *Greedy approximation (bonus)*, or *Auto* (DP unless the fleet is too big for it).
5. **Sidebar → Run sensitivity test:** reruns without the two highest-severity objects.
6. **Sidebar → Download all results (.zip):** every result table as a CSV file.
7. **Tabs:**

| Tab | Shows |
| --- | --- |
| Network | Figure of the corridor network and the chosen forest |
| Kruskal step by step | Animation of Kruskal: drag the **Step** slider, use **Back / Next**, or press **Play** (pick a speed first). The table lists every decision so far. |
| Part A — forest | Kruskal edges, total cost, unreachable objects |
| Repair | Replacement corridors after the extra restrictions, compared with a full rerun |
| Part B — fleet | Which craft takes which job, fuel used, total risk removed, skipped jobs. Below that, the **bonus** comparison: exact DP against the greedy approximation and the upper bound. |
| Sensitivity | Before/after cost, risk and job count |
| What-if editing | Edit corridor costs and restrictions, craft capacities, job fuel and risk, or object severity (double-click a cell). Every other tab re-runs on the edited data; a table at the bottom compares it with the original. **Reset all edits** undoes everything. |
| Benchmarks | The report's benchmark charts with their data, and **Run benchmark** for a live timing run (1–15 s) |
| Input data | The CSVs in use (the edited ones when what-if edits are active) |

Most tables have a **Download … .csv** button under them.

## 6. Run from the command line

```powershell
# Worked example with the repair scenario and the sensitivity test
python main.py --data data/sample --scenario data/sample/scenario.json --sensitivity

# Restrict corridors by hand instead of using scenario.json
python main.py --data data/sample --restrict 4 3 12

# Save the network figure
python main.py --data data/stress200 --figure output/network.png

# Bonus: compare the exact DP with the greedy approximation
python main.py --data data/sample --method both

# Save every result table as CSV
python main.py --data data/sample --scenario data/sample/scenario.json --sensitivity --export output/results

# Skip the size limits (more than 3 craft, capacity over 50, more than 30 jobs)
python main.py --data path/to/big_set --no-limits --method auto
```

| Flag | Meaning |
| --- | --- |
| `--data FOLDER` | Folder with the four CSVs (default `data/sample`) |
| `--scenario FILE` | `scenario.json` listing extra corridors to restrict |
| `--restrict ID ...` | Extra corridor ids to restrict |
| `--sensitivity` | Also rerun without the two highest-severity objects |
| `--figure FILE.png` | Save the network figure |
| `--no-limits` | Turn off the input size limits (the DP may get slow) |
| `--method dp\|greedy\|both\|auto` | Part B solver. `dp` (default) is exact; `greedy` is the bonus approximation; `both` prints a comparison; `auto` uses the DP unless its state space is over 2 million |
| `--export FOLDER` | Also write every result table as a CSV file into FOLDER |

## 7. Make your own dataset

```powershell
python -m debrissweep.generator --objects 50 --islands 2 --seed 3 --out data/my_set
python main.py --data data/my_set
```

Generator flags: `--objects`, `--extra-edges` (extra corridors per object), `--restricted` (share of restricted corridors), `--islands` (pieces the network is split into), `--craft`, `--jobs`, `--seed`, `--out`.

To write the CSVs by hand, copy `data/sample/` and edit it. The column formats are in the [README](../README.md#input-files). The loader lists every problem in a file at once, with line numbers.

## 8. Rebuild the benchmark charts

```powershell
python benchmarks/run_benchmarks.py        # writes docs/figures/*.png and *.csv (a few minutes)
python benchmarks/run_benchmarks.py --quick   # smaller sweep, for a quick check
python benchmarks/make_block_diagram.py    # writes docs/figures/block_diagram.png
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `ModuleNotFoundError: debrissweep` or `streamlit` | The venv isn't active. Run `.venv\Scripts\Activate.ps1`, then retry. |
| `streamlit` not recognised | Same as above, or run `python -m streamlit run app/app.py`. |
| Port 8501 already in use | Another copy is running. Close it, or add `--server.port 8502`. |
| Strange characters in the terminal output | Use Windows Terminal or PowerShell 7; the program already prints UTF-8. |
| `DataError` when loading CSVs | Read the listed lines; each message names the file, line and problem. |

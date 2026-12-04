"""DebrisSweep GUI — CEP-aligned 4-tab view.  Run:  streamlit run app/app.py"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
import time
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "app"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from debrissweep import export, report  # noqa: E402
from debrissweep.kruskal import kruskal_trace  # noqa: E402
from debrissweep.loader import COLUMNS, DataError, parse  # noqa: E402
from debrissweep.pipeline import run, sensitivity  # noqa: E402
from debrissweep.viz import close, draw_kruskal_step, draw_network, layout  # noqa: E402

BUILT_IN = {
    "Worked example": ROOT / "data" / "sample",
    "Disconnected network": ROOT / "data" / "disconnected",
    "Stress test (200 objects)": ROOT / "data" / "stress200",
}
FIGURES = ROOT / "docs" / "figures"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"

st.set_page_config(page_title="DebrisSweep", page_icon="🛰️", layout="wide")


# ---------------- cached helpers ----------------
@st.cache_data(show_spinner=False)
def load(texts: tuple[tuple[str, str], ...]):
    return parse(dict(texts))


def png(fig) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=130, bbox_inches="tight")
    close(fig)
    return buf.getvalue()


@st.cache_data(show_spinner=False)
def network_png(_result, key: str) -> bytes:
    return png(draw_network(_result))


@st.cache_data(show_spinner=False)
def cached_layout(_ds, key: str):
    return layout(_ds)


@st.cache_data(show_spinner=False, max_entries=2000)
def step_png(_ds, _steps, done: int, _pos, key: str) -> bytes:
    return png(draw_kruskal_step(_ds, _steps, done, _pos))


def read_folder(folder: Path) -> tuple[dict[str, str], list[int]]:
    texts = {k: (folder / f"{k}.csv").read_text(encoding="utf-8") for k in COLUMNS}
    scen = folder / "scenario.json"
    extra = json.loads(scen.read_text())["extra_restricted_edges"] if scen.exists() else []
    return texts, extra


def digest(texts: dict[str, str]) -> str:
    return hashlib.md5(repr(sorted(texts.items())).encode()).hexdigest()[:12]


def render_table(title: str, df, download_name: str, key: str) -> None:
    """Wrap st.dataframe + st.download_button into one call."""
    st.markdown(f"**{title}**")
    if df:
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button(f"⬇ Download {download_name}.csv",
                           export.to_csv(df).encode("utf-8-sig"),
                           file_name=f"{download_name}.csv", mime="text/csv", key=f"dl_{key}")
    else:
        st.info(f"No {download_name} rows to show.")


def show_problems(e: DataError) -> None:
    st.markdown("\n".join(f"- {p}" for p in e.problems))


# ---------------- sidebar: input ----------------
st.sidebar.title("🛰️ DebrisSweep")
source = st.sidebar.radio("Dataset", [*BUILT_IN, "Upload my own CSVs"])

texts: dict[str, str] | None = None
default_extra: list[int] = []
if source in BUILT_IN:
    texts, default_extra = read_folder(BUILT_IN[source])
else:
    st.sidebar.caption("Upload all four files. Columns are listed in the README.")
    uploads = {k: st.sidebar.file_uploader(f"{k}.csv", type="csv", key=f"up_{k}") for k in COLUMNS}
    scen = st.sidebar.file_uploader("scenario.json (optional)", type="json")
    if all(uploads.values()):
        texts = {k: f.getvalue().decode("utf-8-sig") for k, f in uploads.items()}
        if scen:
            default_extra = [int(e) for e in json.loads(scen.getvalue()).get("extra_restricted_edges", [])]

st.title("DebrisSweep — space-debris removal planner")
if texts is None:
    st.info("Upload objects.csv, corridors.csv, craft.csv and jobs.csv in the sidebar to start.")
    st.stop()

dkey = digest(texts)  # identifies the active dataset; used in cache keys

try:
    base_ds = load(tuple(sorted(texts.items())))
except DataError as e:
    st.error("The input has problems:")
    show_problems(e)
    st.stop()

# ============================ sidebar: run options ============================
usable_ids = [c for c in base_ds.corridors if not c.restricted]
labels = {c.edge_id: f"#{c.edge_id}: {base_ds.name(c.u)} – {base_ds.name(c.v)} (cost {c.cost})" for c in usable_ids}
extra = st.sidebar.multiselect(
    "Restrict more roads (Rising Water / repair test)", options=list(labels),
    default=[e for e in default_extra if e in labels], format_func=labels.get,
    help="Submerge up to 3 roads and watch the local repair vs full rerun.")

show_sens = st.sidebar.checkbox("Run sensitivity test", value=True,
                                help="Remove the two highest-severity objects and rerun.")

# ============================ run everything ============================
result = run(base_ds, extra)
sres = sensitivity(base_ds, extra) if show_sens and len(base_ds.objects) >= 4 else None

summary = report.summary(result)
headline = st.container()
with headline:
    cols = st.columns(len(summary))
    for col, (k, v) in zip(cols, summary.items()):
        col.metric(k, v)

all_tables = export.tables(result, sres)
st.sidebar.download_button("⬇ Download all results (.zip)", export.zip_bytes(all_tables),
                           file_name="debrissweep_results.zip", mime="application/zip",
                           help=f"{len(all_tables)} CSV files: " + ", ".join(all_tables))

# ============================ 4 TABS ============================
TAB_NAMES = ["Part A — Network", "Part B — Fleet", "Part C — Integration", "Viva & Visuals"]
tabs = dict(zip(TAB_NAMES, st.tabs(TAB_NAMES)))

# ---------------- Part A — Network ----------------
with tabs["Part A — Network"]:
    st.caption("Part A — Network & Reconnection (Kruskal MST + local repair). "
               "Blue: Mission Control tree · orange: isolated trees · green: added by repair · "
               "red dotted: restricted roads. Node colour = severity; hollow nodes are unreachable.")
    st.image(network_png(result, f"{dkey}|{sorted(extra)}"), width="stretch")
    rows = report.forest_rows(result, initial=True)
    render_table("Forest corridors (Part A)", rows, "forest", "forest")
    f = result.initial
    st.caption(f"Spanning {'tree' if f.is_spanning_tree else 'forest'}: total cost {f.total_cost} · "
               f"Mission Control tree cost {f.root_cost} · {len(f.components)} component(s). "
               "Tie-break: corridors tried in order of cost, then higher combined severity, then edge id.")
    if f.unreachable:
        st.warning("Unreachable from Mission Control: " + ", ".join(report.label(base_ds, o) for o in f.unreachable))
    else:
        st.success("Every object is reachable from Mission Control.")

    st.divider()
    st.subheader("Rising Water — Local Repair vs Full Rerun")
    if not result.repair:
        st.info("Select roads to restrict in the sidebar to run the repair test.")
    else:
        s = report.repair_summary(result)
        c1, c2, c3 = st.columns(3)
        c1.metric("Forest cost after repair", s["Forest cost after local repair"],
                  s["Forest cost after local repair"] - s["Forest cost before"], delta_color="inverse")
        c2.metric("Local repair", f"{s['Local repair (ms)']} ms")
        c3.metric("Full rerun", f"{s['Full rerun (ms)']} ms")
        (st.success if result.repair.edges_match else st.error)(
            "Local repair matches full rerun." if result.repair.edges_match else "Local repair differs from full rerun!")
        rows = report.repair_rows(result)
        render_table("Repair steps", rows, "repair_steps", "repair")
        if result.forest.unreachable:
            st.warning("Unreachable after repair: " +
                       ", ".join(report.label(base_ds, o) for o in result.forest.unreachable))

    st.divider()
    st.subheader("Kruskal step by step")
    ds = base_ds
    steps = kruskal_trace(ds)
    n = len(steps)
    st.write("Kruskal considers corridors cheapest-first. A corridor is **accepted** if it joins two "
             "separate trees, **rejected** if it would close a cycle, or **skipped** if restricted.")

    slider_key = "kstep_slider"
    if f"{slider_key}|pending" in st.session_state:
        st.session_state[slider_key] = st.session_state.pop(f"{slider_key}|pending")

    def jump(to: int) -> None:
        st.session_state[f"{slider_key}|pending"] = max(0, min(n, to))

    current = st.session_state.get(slider_key, 0)
    c1, c2, c3, c4 = st.columns(4)
    c1.button("⏮ Start",  on_click=jump, args=(0,),          key="k_start", width="stretch")
    c2.button("◀ Back",   on_click=jump, args=(current - 1,), key="k_back",  width="stretch")
    c3.button("Next ▶",   on_click=jump, args=(current + 1,), key="k_next",  width="stretch")
    play = c4.button("▶ Play all", key="k_play", width="stretch", type="primary")

    done = st.slider("Step", 0, n, key=slider_key)
    pos  = cached_layout(ds, dkey)
    frame = st.empty()
    frame.image(step_png(ds, steps, done, pos, f"kstep|{dkey}|{done}"), width="stretch")

    if play:
        for i in range(done + 1, n + 1):
            time.sleep(0.4)
            frame.image(step_png(ds, steps, i, pos, f"kstep|{dkey}|{i}"), width="stretch")
        jump(n)
        st.rerun()

    words = {"accepted": "Accepted", "cycle": "Rejected — cycle", "restricted": "Skipped — restricted"}
    step_rows = [{"Step": i + 1, "Corridor": s.corridor.edge_id,
                  "Ends": f"{ds.name(s.corridor.u)} – {ds.name(s.corridor.v)}", "Cost": s.corridor.cost,
                  "Decision": words[s.status], "Trees left": s.components, "Cost so far": s.cost_so_far}
                 for i, s in enumerate(steps[:done])]
    if step_rows:
        st.dataframe(step_rows[::-1], width="stretch", hide_index=True, height=260)
    accepted = sum(s.status == "accepted" for s in steps)
    st.caption(f"{n} corridors considered, {accepted} accepted.")

# ---------------- Part B — Fleet ----------------
with tabs["Part B — Fleet"]:
    st.caption("Part B — Relief Allocation (Multiple-Knapsack DP). "
               "Pack removal jobs onto fuel-limited trucks to maximize total risk removed.")
    p = result.plan
    st.subheader(f"Total risk removed: {p.total_risk}")
    rows = report.plan_rows(result)
    render_table("Truck loading plan", rows, "load_plan", "plan")
    rows = report.job_status_rows(result)
    render_table("Every job — status", rows, "job_status", "jobs")
    st.caption(f"DP explored {p.states_explored:,} states.")

    st.divider()
    st.subheader("Edge cases handled by the DP")
    oversized = p.oversized
    unassigned = p.unassigned
    if oversized:
        st.warning(f"Overweight items (heavier than every truck, skipped): {', '.join(map(str, oversized))}")
    if unassigned:
        st.info(f"Over-demand (fits some truck but left out — no capacity): {', '.join(map(str, unassigned))}")
    if not oversized and not unassigned:
        st.success("No edge cases: every job was either loaded or correctly skipped.")

# ---------------- Part C — Integration ----------------
with tabs["Part C — Integration"]:
    st.caption("Part C — Integration & Sensitivity. "
               "Only jobs on reachable objects get loaded. "
               "Remove the top-2 severity objects and see before vs after.")
    st.divider()
    if not show_sens:
        st.info("Turn on **Run sensitivity test** in the sidebar.")
    elif sres is None:
        st.info("Needs at least 3 debris objects.")
    else:
        st.subheader("Sensitivity — without top-2 severity objects: " +
                     " and ".join(report.label(base_ds, o) for o in sres.removed))
        st.caption("Reruns the pipeline on the base network without the two highest-severity objects.")
        rows = report.sensitivity_rows(sres)
        render_table("Baseline vs Without top-2 severity", rows, "sensitivity", "sens")
        if sres.newly_unreachable:
            st.warning("Newly unreachable: " + ", ".join(report.label(base_ds, o) for o in sres.newly_unreachable))
        else:
            st.success("No object loses its link to Mission Control.")

# ---------------- Viva & Visuals ----------------
with tabs["Viva & Visuals"]:
    st.caption("Viva & Visuals — algorithm walkthrough and report figures.")
    st.info("No edits yet. What-if live editing is disabled in this CEP-aligned view; "
            "the core algorithms remain unchanged and fully tested.")
    st.subheader("Report figures")
    charts = [("kruskal", "Part A: Kruskal time follows m·log n"),
              ("repair", "Part A: local repair vs full rerun"),
              ("dp", "Part B: DP time follows N·k·∏(C+1) bound")]
    shown = [(nm, t_) for nm, t_ in charts if (FIGURES / f"{nm}.png").exists()]
    for i in range(0, len(shown), 2):
        cols = st.columns(2)
        for col, (nm, title) in zip(cols, shown[i:i + 2]):
            with col:
                st.markdown(f"**{title}**")
                st.image(str(FIGURES / f"{nm}.png"), width="stretch")
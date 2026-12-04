"""Part B: Multiple-Knapsack DP — load jobs onto k fuel-limited craft.

Textbook formulation
--------------------
State:  dp[i][r1][r2]...[rk]  = max risk removed using the first i jobs,
        where rj = remaining fuel on craft j.

Base case:  dp[0][C1][C2]...[Ck] = 0   (no jobs decided yet, full fuel)

Transition for job i (fuel cost w, risk value v):
    Option A — skip job i:
        dp[i][r1..rk] = dp[i-1][r1..rk]
    Option B — load job i onto craft j  (only if rj >= w):
        dp[i][r1..rk] = dp[i-1][r1..rj-w..rk] + v

We take the max over all options.

After filling the table, we backtrack once to recover which job goes on
which craft.

Time:  O(N * (C1+1) * (C2+1) * ... * (Ck+1))
Space: O(N * (C1+1) * (C2+1) * ... * (Ck+1))

Edge cases handled
------------------
- Oversized job (fuel_cost > every craft's capacity): excluded before DP.
- Over-demand (jobs fit but capacity is full): DP naturally leaves them out.
- No craft: returns empty plan.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .models import Craft, Job


@dataclass
class LoadPlan:
    assignment: dict[int, list[int]]   # craft_id -> list of job_ids on it
    fuel_used:  dict[int, int]         # craft_id -> fuel consumed
    total_risk: int
    unassigned: list[int] = field(default_factory=list)  # fit but not loaded
    oversized:  list[int] = field(default_factory=list)  # too heavy for any craft
    states_explored: int = 0           # filled for complexity reporting

    def craft_of(self, job_id: int) -> int | None:
        return next((c for c, js in self.assignment.items() if job_id in js), None)


def solve(craft: list[Craft], jobs: list[Job]) -> LoadPlan:
    """Multi-knapsack DP: assign jobs to craft to maximise total risk."""
    jobs = sorted(jobs, key=lambda j: j.job_id)

    if not craft:
        return LoadPlan({}, {}, 0, oversized=[j.job_id for j in jobs])

    max_cap = max(c.capacity for c in craft)

    # Edge case: skip jobs heavier than every craft
    oversized = [j.job_id for j in jobs if j.fuel_cost > max_cap]
    items     = [j        for j in jobs if j.fuel_cost <= max_cap]

    caps = [c.capacity for c in craft]  # e.g. [30, 20] for 2 craft
    k    = len(caps)
    N    = len(items)

    # -----------------------------------------------------------------
    # Build DP table: dp[r0][r1]...[r_{k-1}]
    # We use a flat list of lists approach for k up to 3.
    # For generality we represent the state as a tuple of remaining fuels
    # and store dp as a dict: state_tuple -> best_risk_value.
    # This avoids creating a huge multi-dim array when capacities are large.
    # -----------------------------------------------------------------

    # dp maps (r0, r1, ..., r_{k-1}) -> best risk so far
    start_state = tuple(caps)
    dp: dict[tuple, int] = {start_state: 0}

    # choice[i] maps state_after_job_i -> (option, craft_index)
    # option: 0 = skipped, 1 = loaded onto craft craft_index
    choices: list[dict[tuple, tuple[int, int]]] = []

    states_explored = 0

    for job in items:
        w, v = job.fuel_cost, job.risk
        new_dp: dict[tuple, int] = {}
        ch:     dict[tuple, tuple[int, int]] = {}

        for state, risk_so_far in dp.items():
            states_explored += 1

            # Option A: skip this job — state unchanged
            if risk_so_far > new_dp.get(state, -1):
                new_dp[state] = risk_so_far
                ch[state]     = (0, -1)

            # Option B: load onto craft j
            for j in range(k):
                if state[j] >= w:                        # craft j has room
                    new_state    = list(state)
                    new_state[j] -= w
                    new_state    = tuple(new_state)
                    candidate    = risk_so_far + v
                    if candidate > new_dp.get(new_state, -1):
                        new_dp[new_state] = candidate
                        ch[new_state]     = (1, j)       # loaded on craft j

        dp = new_dp
        choices.append(ch)

    # -----------------------------------------------------------------
    # Find the best final state
    # -----------------------------------------------------------------
    best_state = max(dp, key=lambda s: (dp[s], sum(s)))   # max risk, then least fuel used
    total_risk = dp[best_state]

    # -----------------------------------------------------------------
    # Backtrack through choices to recover the assignment
    # -----------------------------------------------------------------
    assignment: dict[int, list[int]] = {c.craft_id: [] for c in craft}
    state = best_state
    for job, ch in zip(reversed(items), reversed(choices)):
        option, j = ch.get(state, (0, -1))
        if option == 1:                                  # job was loaded onto craft j
            assignment[craft[j].craft_id].append(job.job_id)
            # Undo the deduction to get the state before this job
            prev = list(state)
            prev[j] += job.fuel_cost
            state    = tuple(prev)
        # else: job was skipped — state is unchanged going backwards

    for js in assignment.values():
        js.reverse()   # restore chronological order

    # -----------------------------------------------------------------
    # Build the result
    # -----------------------------------------------------------------
    fuel_of = {j.job_id: j.fuel_cost for j in items}
    loaded  = {jid for js in assignment.values() for jid in js}

    return LoadPlan(
        assignment=assignment,
        fuel_used={c.craft_id: sum(fuel_of[jid] for jid in assignment[c.craft_id])
                   for c in craft},
        total_risk=total_risk,
        unassigned=[j.job_id for j in items if j.job_id not in loaded],
        oversized=oversized,
        states_explored=states_explored,
    )


def brute_force(craft: list[Craft], jobs: list[Job]) -> int:
    """Exact best risk by trying every assignment (exponential — tests only)."""
    from itertools import product

    best = 0
    for combo in product(range(len(craft) + 1), repeat=len(jobs)):
        load  = [0] * len(craft)
        value = 0
        for job, slot in zip(jobs, combo):
            if slot:
                load[slot - 1] += job.fuel_cost
                value           += job.risk
        if all(l <= c.capacity for l, c in zip(load, craft)):
            best = max(best, value)
    return best

from __future__ import annotations

from fractions import Fraction

from .knapsack import LoadPlan
from .models import Craft, Job


def density_order(jobs: list[Job]) -> list[Job]:
    """Highest risk per unit of fuel first; ties to higher risk, then lower job id."""
    return sorted(jobs, key=lambda j: (-Fraction(j.risk, j.fuel_cost), -j.risk, j.job_id))


def upper_bound(craft: list[Craft], jobs: list[Job]) -> Fraction:
    """Fractional optimum with every craft's fuel pooled into one tank.

    Any feasible plan uses at most sum(C_j) fuel on jobs that each fit some craft,
    so its risk is at most this value (the LP relaxation of a relaxation).
    """
    if not craft:
        return Fraction(0)
    max_cap = max(c.capacity for c in craft)
    room = sum(c.capacity for c in craft)
    total = Fraction(0)
    for j in density_order([j for j in jobs if j.fuel_cost <= max_cap]):
        if j.fuel_cost <= room:
            total += j.risk
            room -= j.fuel_cost
        else:
            total += Fraction(j.risk * room, j.fuel_cost)
            break
    return total


def greedy(craft: list[Craft], jobs: list[Job]) -> LoadPlan:
    jobs = sorted(jobs, key=lambda j: j.job_id)
    if not craft:
        return LoadPlan({}, {}, 0, oversized=[j.job_id for j in jobs])

    max_cap = max(c.capacity for c in craft)
    oversized = [j.job_id for j in jobs if j.fuel_cost > max_cap]
    items = [j for j in jobs if j.fuel_cost <= max_cap]

    left = [c.capacity for c in craft]
    slots: list[list[int]] = [[] for _ in craft]
    risk = 0
    for job in density_order(items):
        fits = [i for i in range(len(craft)) if left[i] >= job.fuel_cost]
        if fits:
            i = min(fits, key=lambda i: (left[i], i))   # best fit
            left[i] -= job.fuel_cost
            slots[i].append(job.job_id)
            risk += job.risk

    if items:  # best single job (makes the 1-craft bound hold)
        best = max(items, key=lambda j: (j.risk, -j.job_id))
        if best.risk > risk:
            i = min((i for i in range(len(craft)) if craft[i].capacity >= best.fuel_cost),
                    key=lambda i: (craft[i].capacity, i))
            slots = [[] for _ in craft]
            slots[i] = [best.job_id]
            risk = best.risk

    fuel_of = {j.job_id: j.fuel_cost for j in items}
    assignment = {c.craft_id: sorted(s) for c, s in zip(craft, slots)}
    loaded = {jid for s in slots for jid in s}
    return LoadPlan(
        assignment=assignment,
        fuel_used={cid: sum(fuel_of[j] for j in js) for cid, js in assignment.items()},
        total_risk=risk,
        unassigned=[j.job_id for j in items if j.job_id not in loaded],
        oversized=oversized,
        states_explored=0,
    )

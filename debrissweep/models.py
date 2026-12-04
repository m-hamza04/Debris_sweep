"""Plain data records shared by every part of DebrisSweep."""
from __future__ import annotations

from dataclasses import dataclass, field

MISSION_CONTROL_ID = 0  # D4


@dataclass(frozen=True)
class DebrisObject:
    id: int
    name: str
    altitude_km: float
    inclination_deg: float
    mass_kg: float
    severity: int  # 1..10; Mission Control = 0


@dataclass(frozen=True)
class Corridor:
    edge_id: int
    u: int
    v: int
    cost: int
    restricted: bool = False

    def other(self, node: int) -> int:
        return self.v if node == self.u else self.u


@dataclass(frozen=True)
class Craft:
    craft_id: int
    name: str
    capacity: int


@dataclass(frozen=True)
class Job:
    job_id: int
    object_id: int
    fuel_cost: int
    risk: int


@dataclass
class Dataset:
    objects: dict[int, DebrisObject]
    corridors: list[Corridor]
    craft: list[Craft]
    jobs: list[Job] = field(default_factory=list)

    def name(self, object_id: int) -> str:
        return self.objects[object_id].name

    def severity(self, object_id: int) -> int:
        return self.objects[object_id].severity

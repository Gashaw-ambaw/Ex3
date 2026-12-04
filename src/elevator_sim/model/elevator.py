"""Elevator spec (static, contract section 7) and ElevatorState (dynamic, section 8)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Elevator:
    """Static elevator specification. Never changes during a run."""

    id: str
    floors: dict | list
    initial_floor: int
    max_weight_kg: float
    max_persons: int
    door_open_s: float
    door_close_s: float
    max_speed_floors_per_s: float
    acceleration_floors_per_s2: float
    boarding_time_s: dict  # {"mean": float, "std": float, "min": float}

    def stops_at(self, floor: int) -> bool:
        """True if this elevator stops at the given floor."""
        raise NotImplementedError


@dataclass
class ElevatorState:
    """Dynamic state report, sent to the allocator."""

    elevator_id: str
    time_s: float
    floor: int
    queue: list[int] = field(default_factory=list)  # first item = next stop; empty = idle
    persons: Optional[int] = None
    load_kg: Optional[float] = None

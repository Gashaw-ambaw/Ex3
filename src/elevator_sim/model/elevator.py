"""Elevator data: the static spec (contract section 7) and ElevatorState (section 8)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BoardingTime:
    """Boarding time of one passenger: normal distribution with a lower limit."""

    mean: float
    std: float
    min: float


@dataclass(frozen=True)
class ElevatorSpec:
    """Static elevator specification. Never changes during a run."""

    id: str
    floors: tuple[int, ...]  # sorted; a contract range is expanded by the Loader
    initial_floor: int
    max_weight_kg: float
    max_persons: int
    door_open_s: float
    door_close_s: float
    max_speed_floors_per_s: float
    acceleration_floors_per_s2: float
    boarding_time_s: BoardingTime

    def stops_at(self, floor: int) -> bool:
        """True if this elevator stops at the given floor."""
        return floor in self.floors


@dataclass(frozen=True)
class ElevatorState:
    """Dynamic state report, sent to the allocator."""

    elevator_id: str
    time_s: float
    floor: int
    queue: tuple[int, ...] = ()  # first item = next stop; empty = idle
    persons: int | None = None
    load_kg: float | None = None

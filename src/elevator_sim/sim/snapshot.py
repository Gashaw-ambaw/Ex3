"""Snapshot: what the GUI may see of a run at one moment (D10). Data only, and not a contract message."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ElevatorSnapshot:
    """One elevator. `floor` is continuous: 3.5 is halfway between floors 3 and 4."""

    elevator_id: str
    floor: float
    doors: str  # "closed", "opening" or "open"; "open" lasts until the doors are closed again
    persons: int
    queue: tuple[int, ...]  # planned stops, the next one first
    waiting: tuple[int, ...]  # the floor of each passenger who waits for this elevator


@dataclass(frozen=True)
class Snapshot:
    """The virtual time and all elevators, in configuration order."""

    time_s: float
    elevators: tuple[ElevatorSnapshot, ...]

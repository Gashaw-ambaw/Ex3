"""Building (contract section 5)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from .elevator import Elevator

# Contract `Floors`: {"min": int, "max": int} or an explicit list of ints.
Floors = dict | list


@dataclass
class Building:
    """Building definition: floors and its elevators (static data only)."""

    name: str
    floors: Floors
    elevators: list[Elevator] = field(default_factory=list)
    address: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None  # BuildingMetadata, contract section 6

    def floor_set(self) -> set[int]:
        """Return all floors of the building as a set."""
        raise NotImplementedError

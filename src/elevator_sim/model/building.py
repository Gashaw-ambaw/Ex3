"""SimulationConfig, Building and BuildingMetadata (contract sections 4-6)."""
from __future__ import annotations

from dataclasses import dataclass

from .elevator import ElevatorSpec


@dataclass(frozen=True)
class BuildingMetadata:
    """Optional hints about the building."""

    building_type: str | None = None
    lobby_floor: int | None = None
    occupants: int | None = None
    timezone: str | None = None
    notes: str | None = None


@dataclass(frozen=True)
class Building:
    """Building definition: floors and its elevators (static data only)."""

    name: str
    floors: tuple[int, ...]  # sorted; a contract range is expanded by the Loader
    elevators: tuple[ElevatorSpec, ...]
    address: str | None = None
    metadata: BuildingMetadata | None = None


@dataclass(frozen=True)
class SimulationConfig:
    """Root of the configuration file, sent once to the allocator."""

    seed: int
    building: Building

    @property
    def elevators(self) -> tuple[ElevatorSpec, ...]:
        """The elevators, in configuration order."""
        return self.building.elevators

    def floor_set(self) -> frozenset[int]:
        """All floors of the building."""
        return frozenset(self.building.floors)

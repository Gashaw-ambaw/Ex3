"""Nearest-elevator allocator (stub). Has init and allocate, with no base class (D12)."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response


class NearestAllocator:
    """First simple algorithm: nearest suitable elevator. Not implemented yet."""

    def init(self, config: SimulationConfig) -> None:
        """Keep the building data. Called once, before the first request."""
        raise NotImplementedError

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Choose an elevator for one request, using the latest elevator states."""
        raise NotImplementedError

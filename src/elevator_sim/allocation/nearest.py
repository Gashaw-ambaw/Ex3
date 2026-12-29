"""Nearest-elevator allocator (FR-10). Has init and allocate, with no base class (D12)."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response


class NearestAllocator:
    """Chooses the suitable elevator whose reported floor is nearest to `src`.

    Queues are ignored on purpose. "Expected full" (D4) is not checked yet, it is added in P7 step 2.
    """

    def init(self, config: SimulationConfig) -> None:
        """Keep the building data. Called once, before the first request."""
        self.specs = {spec.id: spec for spec in config.elevators}

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Choose an elevator for one request, using the latest elevator states."""
        suitable = []
        for state in states:
            spec = self.specs[state.elevator_id]
            if spec.stops_at(request.src) and spec.stops_at(request.dst):
                suitable.append(state)
        # min keeps the first one on a tie, and the states are in configuration order (D11).
        best = min(suitable, key=lambda state: abs(state.floor - request.src))
        return Response(request.request_id, best.elevator_id)

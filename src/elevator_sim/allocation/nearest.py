"""Nearest-elevator allocator (FR-10). Has init and allocate, with no base class (D12)."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response
from .elevator_model import ElevatorModel


class NearestAllocator:
    """Chooses the suitable elevator whose reported floor is nearest to `src`.

    Queues and times are ignored on purpose. The model is used only to skip an elevator that is expected
    to be full (D4).
    """

    def init(self, config: SimulationConfig) -> None:
        """Start the model of every elevator. Called once, before the first request."""
        self.models = {spec.id: ElevatorModel(spec) for spec in config.elevators}

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Choose an elevator for one request, using the latest elevator states."""
        suitable = []
        for state in states:
            model = self.models[state.elevator_id]
            model.update(request.time_s, state)
            if model.spec.stops_at(request.src) and model.spec.stops_at(request.dst):
                suitable.append(state)
        with_place = [state for state in suitable if not self.models[state.elevator_id].expected_full(request)]
        # min keeps the first one on a tie, and the states are in configuration order (D11).
        best = min(with_place or suitable, key=lambda state: abs(state.floor - request.src))
        self.models[best.elevator_id].add(request, request.time_s)
        return Response(request.request_id, best.elevator_id)

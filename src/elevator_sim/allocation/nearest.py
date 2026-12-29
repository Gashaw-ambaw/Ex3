"""Nearest-elevator allocator (FR-10). Has init and allocate, with no base class (D12)."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response
from .candidates import candidates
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
        # min keeps the first one on a tie.
        _, best = min(candidates(self.models, request, states), key=lambda pair: abs(pair[0].floor - request.src))
        best.add(request, request.time_s)
        return Response(request.request_id, best.spec.id)

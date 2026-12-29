"""ETA insertion allocator (FR-11, EDD section 3): the elevator where the sum of total times grows the least."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response
from .candidates import candidates
from .elevator_model import ElevatorModel


def added_time(model: ElevatorModel, request: Request) -> float:
    """Seconds that this request adds to the sum of total times: its own, and the delay of the others."""
    return model.finish_sum(request) - model.finish_sum() - request.time_s


class InsertionAllocator:
    """Chooses the elevator with the smallest added time. It has init and allocate, with no base class (D12)."""

    def init(self, config: SimulationConfig) -> None:
        """Start the model of every elevator. Called once, before the first request."""
        self.models = {spec.id: ElevatorModel(spec) for spec in config.elevators}

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Choose an elevator for one request, using the latest elevator states."""
        # min keeps the first one on a tie.
        _, best = min(candidates(self.models, request, states), key=lambda pair: added_time(pair[1], request))
        best.add(request, request.time_s)
        return Response(request.request_id, best.spec.id)

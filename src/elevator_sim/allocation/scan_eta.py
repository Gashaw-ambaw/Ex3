"""SCAN-ETA allocator: SCAN stop order with an ETA choice (EDD section 3). A competitor for Insertion.

Not a full SCAN system: every allocator here gets the same SCAN-like stop order (D7), and only the choice differs.
"""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response
from .candidates import candidates
from .elevator_model import ElevatorModel


def pickup_time(model: ElevatorModel, request: Request) -> float:
    """The time at which this elevator is expected to open its doors for the passenger, who calls now.

    A copy of the model runs forward, with all its stops. Who is left behind calls again in the same elevator,
    as in the cost of Insertion (D20).
    """
    model = model._copy()
    model._extra = 0  # as in `finish_sum`: nobody knows where these persons leave
    model.add(request, request.time_s)
    # The same limit as in `finish_sum`.
    for _ in range(3 * (len(model.riders) + len(model.waiting) + 2) ** 2):
        if model.next_event_s is None:
            break
        t = model.next_event_s
        _, boarded, left_behind = model.step()
        if request in boarded:
            return t
        for passenger in sorted(left_behind, key=lambda p: p.request_id):
            model.add(passenger, t)
    return float("inf")  # never boards: the last choice


class ScanEtaAllocator:
    """Chooses the elevator whose sweep reaches the passenger first. It has init and allocate (D12).

    It counts the stops on the way, but not the ride of the passenger or the delay of the others.
    """

    def init(self, config: SimulationConfig) -> None:
        """Start the model of every elevator. Called once, before the first request."""
        self.models = {spec.id: ElevatorModel(spec) for spec in config.elevators}

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Choose an elevator for one request, using the latest elevator states."""
        # min keeps the first one on a tie.
        _, best = min(candidates(self.models, request, states), key=lambda pair: pickup_time(pair[1], request))
        best.add(request, request.time_s)
        return Response(request.request_id, best.spec.id)

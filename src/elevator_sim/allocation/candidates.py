"""The first part of `allocate`, the same for every allocator: which elevators can take this request."""
from __future__ import annotations

from ..model.elevator import ElevatorState
from ..model.request import Request
from .elevator_model import ElevatorModel


def candidates(models: dict, request: Request, states: list[ElevatorState]) -> list[tuple[ElevatorState, ElevatorModel]]:
    """Update all the models. Return the elevators that stop at `src` and `dst`, without those expected full (D4).

    If all of them are expected full, return them all. The order is the order of the configuration (D11).
    """
    suitable = []
    for state in states:
        model = models[state.elevator_id]
        model.update(request.time_s, state)
        if model.spec.stops_at(request.src) and model.spec.stops_at(request.dst):
            suitable.append((state, model))
    return [pair for pair in suitable if not pair[1].expected_full(request)] or suitable

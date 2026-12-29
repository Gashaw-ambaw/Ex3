"""Random boarding time of one passenger (contract 7, D6). Depends only on the seed and the request_id."""
from __future__ import annotations

import random

from ..model.elevator import ElevatorSpec


def boarding_time(seed: int, request_id: str, spec: ElevatorSpec) -> float:
    """Seconds to board, and the same to leave: a normal draw, not below `min`."""
    boarding = spec.boarding_time_s
    z = random.Random(f"{seed}:{request_id}").gauss(0, 1)
    return max(boarding.min, boarding.mean + boarding.std * z)

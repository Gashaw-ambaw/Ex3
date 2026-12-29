"""Simulator: virtual clock and event loop (stub)."""
from __future__ import annotations

from ..model.building import SimulationConfig
from ..model.request import Request, Response


def check_response_floors(config: SimulationConfig, request: Request, response: Response) -> None:
    """Check one Response: same request_id, a known elevator, and it stops at src and dst (rule 8)."""
    where = f"request {request.request_id}"
    if response is None:
        raise ValueError(f"{where}: the allocator returned no Response")
    if response.request_id != request.request_id:
        raise ValueError(f"{where}: the Response has request_id {response.request_id!r}")
    elevator = next((e for e in config.elevators if e.id == response.elevator_id), None)
    if elevator is None:
        raise ValueError(f"{where}: rule 8: unknown elevator {response.elevator_id!r}")
    for floor in (request.src, request.dst):
        if not elevator.stops_at(floor):
            raise ValueError(f"{where}: rule 8: elevator {elevator.id} does not stop at floor {floor}")


class Simulation:
    """Virtual-clock simulator. Owns all randomness, driven by the config `seed`."""

    def __init__(self, config: SimulationConfig, allocator) -> None:
        """Prepare a run at time 0. Nothing is simulated yet."""
        self.config = config
        self.allocator = allocator  # any object with init and allocate (D12)
        self.seed: int = config.seed
        self.now_s: float = 0.0  # virtual time, seconds since t=0

    def run(self, requests: list[Request]) -> list[dict]:
        """Replay requests in time order and return output rows."""
        raise NotImplementedError

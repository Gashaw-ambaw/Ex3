"""Simulator: virtual clock and event loop. It jumps from one event to the next (D13)."""
from __future__ import annotations

from collections import deque

from ..formats.output import EventLog
from ..model.building import SimulationConfig
from ..model.request import Request, Response
from .boarding import boarding_time
from .elevator import Elevator, Passenger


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
        """Prepare a run. Nothing is simulated yet."""
        self.config = config
        self.allocator = allocator  # any object with init and allocate (D12)
        self.elevators: list[Elevator] = []
        self.log = EventLog()

    def run(self, requests: list[Request]) -> EventLog:
        """Run all requests from time 0 until every elevator is idle, and return the event rows."""
        self.elevators = [Elevator(spec) for spec in self.config.elevators]
        self.log = EventLog()
        self.allocator.init(self.config)
        pending = deque(sorted(requests, key=lambda r: (r.time_s, r.request_id)))
        while True:
            # The earliest elevator event. On a tie, min keeps the first in configuration order.
            active = [e for e in self.elevators if e.next_event_s is not None]
            elevator = min(active, key=lambda e: e.next_event_s, default=None)
            # On a tie a request goes first, so a passenger who calls as the doors finish opening boards.
            if pending and (elevator is None or pending[0].time_s <= elevator.next_event_s):
                self._assign(pending.popleft())
            elif elevator is not None:
                self._step(elevator)
            else:
                return self.log

    def _assign(self, request: Request) -> None:
        """Send the states and the request to the allocator, check the answer and add the passenger."""
        t = request.time_s
        states = [elevator.state(t) for elevator in self.elevators]
        try:
            response = self.allocator.allocate(request, states)
        except Exception as error:
            raise ValueError(f"request {request.request_id}: the allocator failed: {error!r}") from error
        check_response_floors(self.config, request, response)
        elevator = next(e for e in self.elevators if e.spec.id == response.elevator_id)
        boarding_s = boarding_time(self.config.seed, request.request_id, elevator.spec)
        self.log.add("ASSIGN", request, elevator.spec.id, request.src, t)
        elevator.add(Passenger(request.request_id, request.src, request.dst, boarding_s), t)

    def _step(self, elevator: Elevator) -> None:
        """Do the next event of one elevator and record who left and who boarded."""
        t = elevator.next_event_s
        left, boarded = elevator.step(t)
        for passenger in left:
            self.log.add("DROPOFF", passenger, elevator.spec.id, passenger.dst, t)
        for passenger in boarded:
            self.log.add("PICKUP", passenger, elevator.spec.id, passenger.src, t)

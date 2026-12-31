"""Simulator: virtual clock and event loop. It jumps from one event to the next (D13)."""
from __future__ import annotations

import math
from collections import deque
from time import perf_counter

from ..formats.output import EventLog, original_id
from ..model.building import SimulationConfig
from ..model.request import Request, Response
from .boarding import boarding_time
from .elevator import Elevator, Passenger
from .snapshot import Snapshot

ALLOCATE_LIMIT_S = 0.5  # NFR-02; calls above it are counted, and nothing is stopped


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
        self.time_s = 0.0  # virtual time
        self.max_allocate_s = 0.0  # the longest `allocate` call, in real seconds (NFR-02)
        self.mean_allocate_s = 0.0  # the mean of all calls so far
        self.allocate_calls = 0  # all calls so far, with the retries
        self.slow_allocate_calls = 0  # those above ALLOCATE_LIMIT_S
        self._pending: deque[Request] = deque()
        self._input_ids: set[str] = set()
        self._used_ids: set[str] = set()

    def run(self, requests: list[Request]) -> EventLog:
        """Run all requests from time 0 until every elevator is idle, and return the event rows."""
        self.start(requests)
        self.advance(math.inf)
        return self.log

    def start(self, requests: list[Request]) -> None:
        """Set everything to time 0 and send the configuration to the allocator. No event happens yet."""
        self.elevators = [Elevator(spec) for spec in self.config.elevators]
        self.log = EventLog()
        self.time_s = 0.0
        self.max_allocate_s = self.mean_allocate_s = 0.0
        self.allocate_calls = self.slow_allocate_calls = 0
        self._input_ids = {request.request_id for request in requests}
        self._used_ids = set(self._input_ids)
        self.allocator.init(self.config)
        self._pending = deque(sorted(requests, key=lambda r: (r.time_s, r.request_id)))

    def advance(self, until: float) -> bool:
        """Do every event up to and including time `until`. Return True when the run is finished.

        Then the clock shows `until`, so a snapshot between two events is exact. At the end of the run
        the clock stays at the last event.
        """
        while True:
            # The earliest elevator event. On a tie, min keeps the first in configuration order.
            active = [e for e in self.elevators if e.next_event_s is not None]
            elevator = min(active, key=lambda e: e.next_event_s, default=None)
            # On a tie a request goes first, so a passenger who calls as the doors finish opening boards.
            request_first = self._pending and (
                elevator is None or self._pending[0].time_s <= elevator.next_event_s
            )
            if not request_first and elevator is None:
                return True
            event_s = self._pending[0].time_s if request_first else elevator.next_event_s
            if event_s > until:
                self.time_s = until
                return False
            self.time_s = event_s
            if request_first:
                self._assign(self._pending.popleft())
            else:
                self._step(elevator)

    def snapshot(self) -> Snapshot:
        """The state at the current virtual time, for the GUI (D10). It changes nothing."""
        return Snapshot(self.time_s, tuple(elevator.snapshot(self.time_s) for elevator in self.elevators))

    def _assign(self, request: Request) -> None:
        """Send the states and the request to the allocator, check the answer and add the passenger."""
        t = request.time_s
        states = [elevator.state(t) for elevator in self.elevators]
        started = perf_counter()
        try:
            response = self.allocator.allocate(request, states)
        except Exception as error:
            raise ValueError(f"request {request.request_id}: the allocator failed: {error!r}") from error
        seconds = perf_counter() - started
        self.max_allocate_s = max(self.max_allocate_s, seconds)
        self.allocate_calls += 1
        self.slow_allocate_calls += seconds > ALLOCATE_LIMIT_S
        self.mean_allocate_s += (seconds - self.mean_allocate_s) / self.allocate_calls
        check_response_floors(self.config, request, response)
        elevator = next(e for e in self.elevators if e.spec.id == response.elevator_id)
        boarding_s = boarding_time(self.config.seed, request.request_id, elevator.spec)
        self.log.add("ASSIGN", request, elevator.spec.id, request.src, t)
        elevator.add(Passenger(request.request_id, request.src, request.dst, boarding_s), t)

    def _step(self, elevator: Elevator) -> None:
        """Do the next event of one elevator, record who left and who boarded, and send the retries (FR-17)."""
        t = elevator.next_event_s
        left, boarded, left_behind = elevator.step(t)
        for passenger in left:
            self.log.add("DROPOFF", passenger, elevator.spec.id, passenger.dst, t)
        for passenger in boarded:
            self.log.add("PICKUP", passenger, elevator.spec.id, passenger.src, t)
        retries = [Request(self._retry_id(p.request_id), t, p.src, p.dst) for p in left_behind]
        for request in sorted(retries, key=lambda r: r.request_id):
            self._assign(request)

    def _retry_id(self, request_id: str) -> str:
        """A free id built from the original one: R5 gives R5-2, then R5-3. Ids already taken are skipped."""
        original = original_id(request_id, self._input_ids)
        number = 2
        while f"{original}-{number}" in self._used_ids:
            number += 1
        self._used_ids.add(f"{original}-{number}")
        return f"{original}-{number}"

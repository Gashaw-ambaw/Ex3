"""The dynamic elevator of the Simulator: its passengers, doors and movement (EDD sections 2, 3 and 5).

It has no clock: the event loop calls `add` for a new passenger and `step` at `next_event_s`.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..model.elevator import ElevatorSpec, ElevatorState
from .motion import distance_after, first_stop_floor, is_braking, last_whole_floor, min_stop_distance
from .motion import stop_time, travel_time
from .snapshot import ElevatorSnapshot
from .stop_order import plan_stops

IDLE, MOVING, OPENING, OPEN = "idle", "moving", "opening", "open"  # OPEN: boarding, then closing


@dataclass(frozen=True)
class Passenger:
    """One assigned passenger. `boarding_s` is used for boarding and for leaving (contract 7)."""

    request_id: str
    src: int
    dst: int
    boarding_s: float


class Elevator:
    """One elevator during a run. The cabin never holds more than `max_persons` (C1)."""

    def __init__(self, spec: ElevatorSpec) -> None:
        """Stand idle at the initial floor, with closed doors."""
        self.spec = spec
        self.riders: list[Passenger] = []
        self.waiting: list[Passenger] = []
        self.direction = 0  # 1 up, -1 down, 0 no passengers and no calls
        self.queue: tuple[int, ...] = ()
        self.phase = IDLE
        self.next_event_s: float | None = None
        self._phase_start_s = 0.0
        self._floor = spec.initial_floor  # where it stands, or where it departed from
        self._target = spec.initial_floor  # the floor it moves to

    def add(self, passenger: Passenger, t: float) -> None:
        """Take a new passenger at time `t` and plan the stops again."""
        self.waiting.append(passenger)
        if self.phase == MOVING:
            self._change_target(t)
        else:
            self._plan_at_floor()
            if self.phase == IDLE:
                self._next_stop(t)

    def step(self, t: float) -> tuple[list[Passenger], list[Passenger], list[Passenger]]:
        """Do the event of `next_event_s`. Return who left, who boarded and who was left behind (full cabin).

        The lists are empty unless the doors have just opened.
        """
        if self.phase == OPENING:
            return self._doors_open(t)
        if self.phase == MOVING:
            self._floor = self._target
            self.phase = IDLE  # stopped with closed doors; _next_stop chooses what comes next
            self._plan_at_floor()
        self._next_stop(t)  # after an arrival, or after the doors closed
        return [], [], []

    def position(self, t: float) -> float:
        """Continuous position in floors. At rest it is exactly the floor."""
        if self.phase != MOVING:
            return self._floor
        return self._floor + self.direction * distance_after(t - self._phase_start_s, self._distance(), *self._limits())

    def state(self, t: float) -> ElevatorState:
        """The report for the allocator (contract 8)."""
        floor = last_whole_floor(self.position(t), self.direction) if self.phase == MOVING else self._floor
        return ElevatorState(self.spec.id, t, floor, self.queue, persons=len(self.riders))

    def snapshot(self, t: float) -> ElevatorSnapshot:
        """What the GUI shows (D10)."""
        doors = self.phase if self.phase in (OPENING, OPEN) else "closed"
        waiting = tuple(p.src for p in self.waiting)
        return ElevatorSnapshot(self.spec.id, self.position(t), doors, len(self.riders), self.queue, waiting)

    def _limits(self) -> tuple[float, float]:
        return self.spec.max_speed_floors_per_s, self.spec.acceleration_floors_per_s2

    def _distance(self) -> int:
        """Floors of the current trip."""
        return abs(self._target - self._floor)

    def _change_target(self, t: float) -> None:
        """While moving: plan from the first floor where it can stop. The target is fixed once braking starts."""
        elapsed, distance = t - self._phase_start_s, self._distance()
        position = first_stop_floor(
            self._floor, self.direction, min_stop_distance(elapsed, distance, *self._limits())
        )
        self.queue = plan_stops(position, self.direction, self.riders, self.waiting, self._blocked())
        if not is_braking(elapsed, distance, *self._limits()):
            self._go_to(self.queue[0])

    def _go_to(self, floor: int) -> None:
        """Set the target of the trip that started at `_phase_start_s`."""
        self._target = floor
        self.next_event_s = self._phase_start_s + travel_time(self._distance(), *self._limits())

    def _plan_at_floor(self) -> None:
        """Standing at a floor: choose the direction, then plan the stops.

        With riders the direction stays. Without riders it is toward the next stop. If the next stop is here,
        it turns only when nobody here goes in the current direction.
        """
        if not self.riders:
            direction = self.direction or 1
            stops = plan_stops(self._floor, direction, [], self.waiting)
            if not stops:
                self.direction = 0
            elif stops[0] != self._floor:
                self.direction = 1 if stops[0] > self._floor else -1
            else:
                self.direction = direction if self._boarding_list(direction) else -direction
        self.queue = plan_stops(self._floor, self.direction, self.riders, self.waiting, self._blocked())

    def _blocked(self) -> int | None:
        """The floor a full elevator must leave before it opens there again (D17).

        Only after the doors opened there: a planned pickup opens the doors also when the cabin is full.
        """
        full = len(self.riders) >= self.spec.max_persons
        return self._floor if full and self.phase in (OPEN, MOVING) else None

    def _boarding_list(self, direction: int) -> list[Passenger]:
        """Who waits at this floor and goes in this direction (D17)."""
        return [p for p in self.waiting if p.src == self._floor and (p.dst - p.src) * direction > 0]

    def _next_stop(self, t: float) -> None:
        """Doors are closed: open them if the next stop is here, else depart. With no stops, stay idle."""
        self._phase_start_s = t
        if not self.queue:
            self.phase, self.next_event_s = IDLE, None
        elif self.queue[0] == self._floor:
            self.phase, self.next_event_s = OPENING, t + self.spec.door_open_s
        else:
            self.phase = MOVING
            self._go_to(self.queue[0])

    def _doors_open(self, t: float) -> tuple[list[Passenger], list[Passenger], list[Passenger]]:
        """Doors are fully open: passengers leave first, then the boarding list is fixed (D17)."""
        left = [p for p in self.riders if p.dst == self._floor]
        self.riders = [p for p in self.riders if p.dst != self._floor]
        self._plan_at_floor()  # with an empty cabin it may turn here
        boarding_list = self._boarding_list(self.direction)  # in the order they were assigned
        places = self.spec.max_persons - len(self.riders)
        boarded, left_behind = boarding_list[:places], boarding_list[places:]
        self.waiting = [p for p in self.waiting if p not in boarding_list]
        self.riders += boarded
        self.phase = OPEN
        self._plan_at_floor()
        times = [p.boarding_s for p in left + boarded]
        self.next_event_s = self._phase_start_s + stop_time(self.spec.door_open_s, self.spec.door_close_s, times)
        self._phase_start_s = t
        return left, boarded, left_behind

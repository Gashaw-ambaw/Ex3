"""The allocator's own model of one elevator (D18, EDD section 3), used for "expected full" (D4)
and for the cost of Insertion.

The formulas and `plan_stops` are copies of the Simulator's on purpose (D14); a test compares them.
Plain classes and simple modules only, so that the file can move to the board (Q-5).
"""
from math import ceil, sqrt

from ..model.elevator import ElevatorSpec, ElevatorState
from ..model.request import Request

IDLE, MOVING, OPENING, OPEN = "idle", "moving", "opening", "open"  # OPEN: boarding, then closing
ROUNDING = 1e-9  # floors; hides float errors such as 4.999999999999999 instead of 5
SAME_TIME = 1e-6  # seconds; two sums of the same times may differ by a float error


# --- Copies of the formulas (EDD section 5) ---

def travel_time(d: float, v: float, a: float) -> float:
    """Seconds to travel `d` floors from rest to rest."""
    if d <= v * v / a:  # never reaches full speed
        return 2 * sqrt(d / a)
    return d / v + v / a


def _shortest_trip(t: float, v: float, a: float) -> float:
    """Distance travelled in `t` seconds plus the braking distance, before any braking starts."""
    return a * t * t if t <= v / a else v * t


def min_stop_distance(t: float, d: float, v: float, a: float) -> float:
    """Shortest trip that is still possible `t` seconds after departure for `d` floors."""
    return min(d, _shortest_trip(t, v, a))


def is_braking(t: float, d: float, v: float, a: float) -> bool:
    """True if braking for a trip of `d` floors has started."""
    return _shortest_trip(t, v, a) > d + ROUNDING


def first_stop_floor(start: int, direction: int, distance: float) -> int:
    """First floor where the elevator can still stop."""
    return start + direction * ceil(distance - ROUNDING)


def stop_time(door_open_s: float, door_close_s: float, passengers: int, mean: float) -> float:
    """Seconds of one stop, when `passengers` leave or board. The allocator uses the mean time (C5)."""
    return door_open_s + passengers * mean + door_close_s


def plan_stops(position: int, direction: int, riders, waiting, blocked=None) -> tuple:
    """Copy of the stop-order rule (D7, D16): the floors to stop at, in order."""
    ahead, opposite, behind = {rider.dst for rider in riders}, set(), set()
    for passenger in waiting:
        if (passenger.dst - passenger.src) * direction < 0:
            floors = opposite
        elif (passenger.src - position) * direction >= 0 and passenger.src != blocked:
            floors = ahead
        else:
            floors = behind
        floors.update((passenger.src, passenger.dst))

    stops = []
    for floors, way in ((ahead, direction), (opposite, -direction), (behind, direction)):
        for floor in sorted(floors, reverse=way < 0):
            if not stops or stops[-1] != floor:  # the same floor between two passes is one stop
                stops.append(floor)
    return tuple(stops)


# --- The model ---

class ElevatorModel:
    """What the allocator believes about one elevator. Its passengers are the Requests assigned to it.

    It moves like the simulated elevator, with the mean boarding time. It may be early or late, and `update`
    corrects it. An error changes only the quality of the choice.
    """

    def __init__(self, spec: ElevatorSpec) -> None:
        """Stand idle at the initial floor, with closed doors."""
        self.spec = spec
        self.riders = []
        self.waiting = []
        self.direction = 0  # 1 up, -1 down, 0 no passengers and no calls
        self.queue = ()
        self.phase = IDLE
        self.next_event_s = None
        self._extra = 0  # reported `persons` minus the riders the model knows
        self._phase_start_s = 0.0
        self._floor = spec.initial_floor  # where it stands, or where it departed from
        self._target = spec.initial_floor  # the floor it moves to

    def persons(self) -> int:
        """Persons in the cabin. Right after `update` it is the reported `persons`, if the report had it."""
        return max(0, len(self.riders) + self._extra)

    def add(self, request: Request, t: float) -> None:
        """Take a passenger who was assigned to this elevator at time `t`."""
        self.waiting.append(request)
        self._plan(t)

    def update(self, t: float, state: ElevatorState) -> None:
        """Advance to time `t`, then correct the model from the report."""
        self._extra = 0  # an old difference is mostly a matter of seconds: here it would count someone twice
        while self.next_event_s is not None and self.next_event_s < t:
            self.step()
        # An event at `t` itself may have happened or not. It has, if the stop here is no longer in the queue.
        while self._stop_is_done(state) and self.next_event_s is not None and self.next_event_s <= t + SAME_TIME:
            self.step()
        at_reported_floor = self._floor == state.floor
        if self.phase == OPENING and at_reported_floor and (not state.queue or state.queue[0] != self._floor):
            self.step()  # the stop is no longer in the queue, so the doors have opened

        riders, waiting = self._who_is_left(state.queue)
        changed = len(riders) != len(self.riders) or len(waiting) != len(self.waiting)
        self.riders, self.waiting = riders, waiting
        self._extra = 0 if state.persons is None else state.persons - len(riders)
        at_doors = self.phase in (OPENING, OPEN) and at_reported_floor
        if not at_doors and (changed or not state.queue):  # the model was wrong: stand at the reported floor
            self._floor = self._target = state.floor
            self.phase, self.next_event_s = IDLE, None
            changed = True
        if changed:
            next_floors = [floor for floor in state.queue if floor != self._floor]
            if riders and next_floors:
                self.direction = 1 if next_floors[0] > self._floor else -1
            self._plan(t)

    def expected_full(self, request: Request) -> bool:
        """True if there will be no place for this passenger when the doors open at `src` (D4)."""
        if request.src == self._blocked():
            return True
        model = self._copy()
        model.add(request, request.time_s)
        # At most 2 stops for a passenger and 3 events for a stop, plus one stop that has already started.
        for _ in range(6 * (len(model.riders) + len(model.waiting) + 1) + 3):
            if model.next_event_s is None:
                break
            _, boarded, left_behind = model.step()
            if request in boarded:
                return False
            if request in left_behind:
                return True
        return True  # never boards: D4 still chooses an elevator if all are expected full

    def finish_sum(self, new=None) -> float:
        """Run a copy forward until nobody is left, and return the sum of the times at which they arrive.

        `new` is one more passenger, who calls now. Who is left behind calls again in the same elevator (D20).
        """
        model = self._copy()
        model._extra = 0  # nobody knows where these persons leave, so they would fill the cabin forever
        if new is not None:
            model.add(new, new.time_s)
        passengers = len(model.riders) + len(model.waiting)
        total = t = 0.0
        # Between two failures of one passenger somebody arrives, so this limit is enough.
        for _ in range(3 * (passengers + 2) ** 2):
            if model.next_event_s is None:
                break
            t = model.next_event_s
            left, _, left_behind = model.step()
            total += len(left) * t
            for passenger in sorted(left_behind, key=lambda p: p.request_id):
                model.add(passenger, t)
        return total + (len(model.riders) + len(model.waiting)) * t

    def step(self) -> tuple:
        """Do the next event. Return who left, who boarded and who was left behind (full cabin)."""
        t = self.next_event_s
        if self.phase == OPENING:
            return self._doors_open(t)
        if self.phase == MOVING:
            self._floor = self._target
            self.phase = IDLE
            self._plan_at_floor()
        self._next_stop(t)  # after an arrival, or after the doors closed
        return [], [], []

    def _copy(self):
        """A copy to run forward. The passengers and the spec never change, so they are shared."""
        model = ElevatorModel(self.spec)
        model.riders, model.waiting = list(self.riders), list(self.waiting)
        model.direction, model.queue = self.direction, self.queue
        model.phase, model.next_event_s = self.phase, self.next_event_s
        model._extra, model._phase_start_s = self._extra, self._phase_start_s
        model._floor, model._target = self._floor, self._target
        return model

    def _stop_is_done(self, state: ElevatorState) -> bool:
        """The model's next stop is the reported floor, but in the report it is not the next stop any more."""
        return self.queue[:1] == (state.floor,) and state.queue[:1] != (state.floor,)

    def _who_is_left(self, queue) -> tuple:
        """The three rules of D18: riders and waiting passengers, after a look at the reported queue."""
        riders = [p for p in self.riders if p.dst in queue]
        waiting = []
        for passenger in self.waiting:
            if passenger.dst not in queue:
                continue  # has left
            if passenger.src in queue:
                waiting.append(passenger)  # proves nothing, the model decides
            elif len(riders) < self.spec.max_persons:
                riders.append(passenger)  # no longer waiting; with no place, a repeat request replaces them
        return riders, waiting

    def _limits(self) -> tuple:
        return self.spec.max_speed_floors_per_s, self.spec.acceleration_floors_per_s2

    def _plan(self, t: float) -> None:
        """Plan again after the passengers changed."""
        if self.phase == MOVING:
            self._change_target(t)
        else:
            self._plan_at_floor()
            if self.phase == IDLE:
                self._next_stop(t)

    def _change_target(self, t: float) -> None:
        """While moving: plan from the first floor where it can stop. The target is fixed once braking starts."""
        elapsed, distance = t - self._phase_start_s, abs(self._target - self._floor)
        position = first_stop_floor(
            self._floor, self.direction, min_stop_distance(elapsed, distance, *self._limits())
        )
        self.queue = plan_stops(position, self.direction, self.riders, self.waiting, self._blocked())
        ahead = (self.queue[0] - position) * self.direction >= 0  # false only after a wrong guess about a rider
        if ahead and not is_braking(elapsed, distance, *self._limits()):
            self._go_to(self.queue[0])

    def _go_to(self, floor: int) -> None:
        """Set the target of the trip that started at `_phase_start_s`."""
        self._target = floor
        self.next_event_s = self._phase_start_s + travel_time(abs(floor - self._floor), *self._limits())

    def _plan_at_floor(self) -> None:
        """Standing at a floor: choose the direction, then plan the stops. With riders the direction stays."""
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
        # Only after a wrong guess (riders for both directions). Without it the model may pass here forever.
        if self.queue[:1] != (self._floor,) and any(p.dst == self._floor for p in self.riders):
            self.queue = (self._floor,) + self.queue  # MicroPython has no (x, *y)

    def _blocked(self):
        """The floor a full elevator must leave before it opens there again (D17), or None."""
        full = self.persons() >= self.spec.max_persons
        return self._floor if full and self.phase in (OPEN, MOVING) else None

    def _boarding_list(self, direction: int) -> list:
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
            self.direction = 1 if self.queue[0] > self._floor else -1  # new only after a wrong guess
            self._go_to(self.queue[0])

    def _doors_open(self, t: float) -> tuple:
        """Doors are fully open: passengers leave first, then the boarding list is fixed (D17)."""
        left = [p for p in self.riders if p.dst == self._floor]
        self.riders = [p for p in self.riders if p.dst != self._floor]
        self._plan_at_floor()  # with an empty cabin it may turn here
        boarding_list = self._boarding_list(self.direction)  # in the order they were assigned
        places = max(0, self.spec.max_persons - self.persons())
        boarded, left_behind = boarding_list[:places], boarding_list[places:]
        self.waiting = [p for p in self.waiting if p not in boarding_list]
        self.riders += boarded
        self.phase = OPEN
        self._plan_at_floor()
        self.next_event_s = self._phase_start_s + stop_time(
            self.spec.door_open_s, self.spec.door_close_s, len(left) + len(boarded), self.spec.boarding_time_s.mean
        )
        self._phase_start_s = t
        return left, boarded, left_behind

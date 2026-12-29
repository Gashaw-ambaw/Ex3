# Tests for the dynamic Elevator: door cycle, change of target, turn at a stop, position and state.
# Values of contract 12: v 0.8, a 0.3, doors 2.0 and 2.5, boarding 1.2. Expected times are by hand.
import random
from dataclasses import replace

import pytest
from test_model import make_spec

from elevator_sim.model.elevator import ElevatorState
from elevator_sim.sim.elevator import Elevator, Passenger

HALF_OF_3_FLOORS = (3 / 0.8 + 0.8 / 0.3) / 2  # half the time of a trip of 3 floors


def elevator_at(floor, max_persons=13):
    return Elevator(replace(make_spec(tuple(range(-5, 21))), initial_floor=floor, max_persons=max_persons))


def call(request_id, src, dst, boarding_s=1.2):
    return Passenger(request_id, src, dst, boarding_s)


def drive(elevator, calls):
    """Add each (time, passenger) at its time, run to the end, and return (pickups, dropoffs) by id."""
    pickups, dropoffs = {}, {}

    def run_until(limit):
        while elevator.next_event_s is not None and elevator.next_event_s < limit:
            t = elevator.next_event_s
            left, boarded, _ = elevator.step(t)
            dropoffs.update((p.request_id, t) for p in left)
            pickups.update((p.request_id, t) for p in boarded)

    for t, passenger in calls:
        run_until(t)
        elevator.add(passenger, t)
    run_until(float("inf"))
    return pickups, dropoffs


def near(**times):
    return {key: pytest.approx(value, abs=0.005) for key, value in times.items()}


def test_starts_idle():
    elevator = elevator_at(-2)
    assert elevator.next_event_s is None
    assert elevator.position(10) == -2
    assert elevator.state(10) == ElevatorState("E1", 10, -2, (), persons=0)


def test_door_cycle_of_one_passenger():
    """0 to 7: doors open 2.00, closed 5.70, arrival 17.12, doors open 19.12, closed 22.82."""
    elevator = elevator_at(0)
    rider = call("R1", 0, 7)
    elevator.add(rider, 0)
    seen = []
    while elevator.next_event_s is not None:
        t = elevator.next_event_s
        seen.append((pytest.approx(t, abs=0.005), *elevator.step(t)))
    assert [(2.0, [], [rider], []), (5.7, [], [], []), (17.12, [], [], []), (19.12, [rider], [], []), (22.82, [], [], [])] == seen


def test_state_during_a_trip():
    """The floor leaves the queue when the doors are open. `persons` counts from PICKUP until DROPOFF."""
    elevator = elevator_at(0)
    elevator.add(call("R1", 0, 7), 0)
    states = [elevator.state(1)]
    while elevator.next_event_s is not None:
        t = elevator.next_event_s
        elevator.step(t)
        states.append(elevator.state(t))
    assert [(s.floor, s.queue, s.persons) for s in states] == [
        (0, (0, 7), 0),  # opening
        (0, (7,), 1),  # open
        (0, (7,), 1),  # leaving floor 0
        (7, (7,), 1),  # opening
        (7, (), 0),  # open
        (7, (), 0),  # idle
    ]
    assert all(s.load_kg is None for s in states)


def test_each_passenger_uses_their_own_boarding_time():
    elevator = elevator_at(0)
    elevator.add(call("R1", 0, 7, boarding_s=1.0), 0)
    elevator.add(call("R2", 0, 7, boarding_s=2.0), 0)
    elevator.step(2.0)
    assert elevator.next_event_s == pytest.approx(2.0 + 3.0 + 2.5)


@pytest.mark.parametrize(
    "t, queue, pickups, dropoffs",
    [
        (1, (6, 12, 9, 2), near(R2=5.65, R1=33.63), near(R2=21.52, R1=50.75)),
        (1.8, (6, 12, 9, 2), near(R2=5.65, R1=33.63), near(R2=21.52, R1=50.75)),
        (1.9, (9, 2, 6, 12), near(R1=9.67, R2=40.15), near(R1=26.78, R2=56.02)),
    ],
)
def test_change_of_target(t, queue, pickups, dropoffs):
    """TC-44 a: the elevator goes from 5 to 9, and a call at 6 comes before or after it is too late."""
    elevator = elevator_at(5)
    elevator.add(call("R1", 9, 2), 0)
    elevator.add(call("R2", 6, 12), t)
    assert elevator.state(t).queue == queue
    assert drive(elevator, []) == (pickups, dropoffs)


def test_turn_at_a_stop():
    """TC-44 b: the cabin empties at 5 and R2 boards there to go down, in one door cycle."""
    result = drive(elevator_at(0), [(0, call("R1", 0, 5)), (1, call("R2", 5, 0))])
    assert result == (near(R1=2.0, R2=16.62), near(R1=16.62, R2=32.43))


def test_stop_without_opening():
    """TC-44 c: a call above comes while braking for 9. The elevator halts there and goes on to 12."""
    result = drive(elevator_at(5), [(0, call("R1", 9, 2)), (6, call("R2", 12, 15))])
    assert result == (near(R2=16.08, R1=44.07), near(R2=28.20, R1=61.18))


def test_exact_braking_moment():
    """Braking for 9 starts at 5.0. A call at 5.0 still moves the target to 12, and just after it does not."""
    for start in (0, 98765.4321):  # the large time adds a rounding error
        for delay, arrival in ((5.0, 7 / 0.8 + 0.8 / 0.3), (5.001, 4 / 0.8 + 0.8 / 0.3)):
            elevator = elevator_at(5)
            elevator.add(call("R1", 9, 2), start)
            elevator.add(call("R2", 12, 15), start + delay)
            assert elevator.next_event_s == pytest.approx(start + arrival, abs=1e-6)


@pytest.mark.parametrize(
    "start, src, dst, t, position, floor",
    [
        # Up from -2 to 1. The last floor passed is below the position.
        (-2, 1, -1, 0, -2, -2),
        (-2, 1, -1, 1, -1.85, -2),
        (-2, 1, -1, HALF_OF_3_FLOORS, -0.5, -1),
        (-2, 1, -1, 2 * HALF_OF_3_FLOORS, 1, 1),
        # Down from 1 to -2. The last floor passed is above the position.
        (1, -2, 0, 0, 1, 1),
        (1, -2, 0, 1, 0.85, 1),
        (1, -2, 0, HALF_OF_3_FLOORS, -0.5, 0),
        (1, -2, 0, 2 * HALF_OF_3_FLOORS, -2, -2),
    ],
)
def test_position_and_floor_with_negative_floors(start, src, dst, t, position, floor):
    elevator = elevator_at(start)
    elevator.add(call("R1", src, dst), 0)
    assert elevator.position(t) == pytest.approx(position)
    assert elevator.state(t).floor == floor


@pytest.mark.parametrize("start, end", [(-5, 4), (4, -5), (-1, -4), (-4, -1)])
def test_floor_never_goes_back_and_is_exact_at_rest(start, end):
    """Start at a time with rounding errors. The floor changes one by one, and ends exactly at `end`."""
    step = 1 if end > start else -1
    elevator = elevator_at(start)
    elevator.add(call("R1", end, start), 1234.567)
    arrival = elevator.next_event_s
    floors = [elevator.state(1234.567 + (arrival - 1234.567) * i / 1000).floor for i in range(1001)]
    assert list(dict.fromkeys(floors)) == list(range(start, end + step, step))
    assert floors == sorted(floors, reverse=step < 0)
    elevator.step(arrival)
    assert elevator.position(arrival) == end
    assert elevator.state(arrival).floor == end


def test_random_runs_deliver_everyone():
    """100 fixed seeds, 1 to 3 places: everyone is delivered, the cabin is never over its limit,
    and no rider ever moves away from their floor. Who is left behind calls again at once."""
    for seed in range(100):
        rng = random.Random(seed)
        elevator = elevator_at(rng.randint(-5, 20), max_persons=rng.randint(1, 3))
        calls, t = [], 0.0
        for n in range(25):
            t += rng.choice([0, rng.uniform(0, 3), rng.uniform(0, 40)])
            src, dst = rng.sample(range(-5, 21), 2)
            calls.append((t, call(f"R{n}", src, dst, rng.uniform(0.3, 2))))
        ids = {passenger.request_id for _, passenger in calls}
        delivered = []
        for _ in range(3000):  # a limit, so a stuck elevator fails and does not run forever
            if calls and (elevator.next_event_s is None or calls[0][0] <= elevator.next_event_s):
                now, passenger = calls.pop(0)
                elevator.add(passenger, now)
            elif elevator.next_event_s is not None:
                now = elevator.next_event_s
                left, _, left_behind = elevator.step(now)
                assert len(elevator.riders) <= elevator.spec.max_persons, seed
                for passenger in left_behind:
                    elevator.add(passenger, now)
                assert all(p.dst == elevator.position(now) for p in left), seed
                delivered += [p.request_id for p in left]
            else:
                break
            if elevator.next_event_s is not None:
                here, there = elevator.position(now), elevator.position(elevator.next_event_s)
                for rider in elevator.riders:
                    assert (rider.dst - rider.src) * elevator.direction > 0, (seed, rider)
                    assert abs(rider.dst - there) <= abs(rider.dst - here) + 1e-9, (seed, rider)
        assert len(delivered) == len(ids) and set(delivered) == ids, seed


def test_full_cabin_takes_the_first_assigned():
    elevator = elevator_at(0, max_persons=2)
    first, second, third = (call(f"R{n}", 0, 5) for n in (3, 1, 2))
    for passenger in (first, second, third):
        elevator.add(passenger, 0)
    assert elevator.step(2.0) == ([], [first, second], [third])
    assert elevator.state(2.0).persons == 2
    assert elevator.queue == (5,)  # who is left behind is no longer waiting for this elevator


def test_who_leaves_makes_room():
    elevator = elevator_at(0, max_persons=1)
    first, second = call("R1", 0, 5), call("R2", 5, 9)
    result = drive(elevator, [(0, first), (1, second)])
    assert result == (near(R1=2.0, R2=16.62), near(R1=16.62, R2=31.18))

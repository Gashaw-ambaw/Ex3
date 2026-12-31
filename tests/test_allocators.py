# Tests for the allocators: Nearest, SCAN-ETA and Insertion with "expected full" (D4), and the allocator's model of one elevator (D18).
import random
from dataclasses import replace

import pytest
from test_model import make_spec

from elevator_sim.allocation.elevator_model import IDLE, OPEN, ElevatorModel
from elevator_sim.allocation.insertion import InsertionAllocator, added_time
from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.allocation.scan_eta import ScanEtaAllocator, pickup_time
from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import BoardingTime, ElevatorState
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import Simulation

ALL = tuple(range(-2, 21))


@pytest.mark.parametrize(
    "served, floors, persons, src, dst, expected",
    [
        pytest.param([ALL, ALL], [0, 8], [1, 1], 6, 1, "E2", id="nearest floor"),
        pytest.param([ALL, ALL], [8, 4], [1, 1], 6, 1, "E1", id="tie, first in the configuration"),
        pytest.param([ALL, (0, 6)], [20, 6], [1, 1], 6, 1, "E1", id="nearest does not stop at dst"),
        pytest.param([ALL, (0, 6)], [20, 6], [1, 1], 1, 6, "E1", id="nearest does not stop at src"),
        pytest.param([ALL, ALL], [3, -2], [1, 1], -1, 5, "E2", id="negative floors"),
        pytest.param([ALL, ALL], [0, 8], [1, 13], 6, 1, "E1", id="nearest is expected full"),
        pytest.param([ALL, ALL], [0, 8], [13, 13], 6, 1, "E2", id="all expected full, the nearest anyway"),
        pytest.param([ALL, (0, 6)], [0, 6], [13, 1], 6, 1, "E1", id="the only suitable one is expected full"),
    ],
)
def test_nearest(served, floors, persons, src, dst, expected):
    specs = tuple(replace(make_spec(f), id=f"E{i}") for i, f in enumerate(served, start=1))
    allocator = NearestAllocator()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    # A long queue at every elevator does not matter: Nearest looks at the floor only.
    states = [ElevatorState(s.id, 0.0, floor, (9, 3), n) for s, floor, n in zip(specs, floors, persons)]
    assert allocator.allocate(Request("R1", 0.0, src, dst), states) == Response("R1", expected)


def test_nearest_remembers_its_choices():
    """TC-21 without `persons`: the only place of E1 is given to R1, so R2 gets E2, although E1 is nearer."""
    specs = tuple(replace(make_spec(ALL), id=f"E{i}", max_persons=1) for i in (1, 2))
    allocator = NearestAllocator()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    idle = [ElevatorState("E1", 0.0, 0), ElevatorState("E2", 0.0, 9)]
    assert allocator.allocate(Request("R1", 0.0, 0, 5), idle).elevator_id == "E1"
    busy = [ElevatorState("E1", 0.0, 0, (0, 5)), ElevatorState("E2", 0.0, 9)]
    assert allocator.allocate(Request("R2", 0.0, 0, 5), busy).elevator_id == "E2"


def model_at(floor, max_persons=13):
    """The allocator's model of E1. Values of contract 12."""
    return ElevatorModel(replace(make_spec(ALL), initial_floor=floor, max_persons=max_persons))


def report(t, floor, queue, persons=None):
    return ElevatorState("E1", t, floor, queue, persons)


def ids(passengers):
    return [p.request_id for p in passengers]


def test_shared_floor():
    """TC-46: R1 has left at 5. Floor 5 is still in the queue, but for R2."""
    model = model_at(0)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    model.add(Request("R2", 0.0, 8, 5), 0.0)
    model.update(22.0, report(22.0, 5, (8, 5)))
    assert (ids(model.riders), ids(model.waiting), model.persons()) == ([], ["R2"], 0)
    model.update(22.0, report(22.0, 5, (8, 5), persons=3))
    assert (ids(model.waiting), model.persons()) == (["R2"], 3)


def test_old_persons_difference_is_not_used_again():
    """The real passenger boarded a moment before the model's. The difference must not fill the only place."""
    model = model_at(0, max_persons=1)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    model.update(1.9, report(1.9, 0, (0, 5), persons=1))
    assert (ids(model.waiting), model.persons()) == (["R1"], 1)
    model.update(3.0, report(3.0, 0, (0, 5), persons=1))  # the model's doors opened at 2.0
    assert (ids(model.riders), ids(model.waiting), model.persons()) == (["R1"], [], 1)


def test_missing_floors():
    """D18: without `dst` the passenger has left. Without `src` they are in the cabin."""
    model = model_at(0)
    model.add(Request("R1", 0.0, 3, 9), 0.0)
    model.add(Request("R2", 0.0, 4, 8), 0.0)
    model.update(1.0, report(1.0, 4, (9,)))
    assert (ids(model.riders), ids(model.waiting), model.queue) == (["R1"], [], (9,))


@pytest.mark.parametrize(
    "t, floor, phase, next_event_s",
    [
        # By hand: doors open at 0 at 2.0, closed 5.70, arrival at 5 at 14.62, open 16.62, closed 20.32.
        pytest.param(17.0, 5, OPEN, 20.32, id="unloading: keep the door phase"),
        pytest.param(15.0, 5, OPEN, 20.32, id="the model is late: the doors have opened"),
        pytest.param(12.0, 5, IDLE, None, id="the model still moves: idle at the reported floor"),
        pytest.param(17.0, 7, IDLE, None, id="door phase at another floor: idle at the reported floor"),
    ],
)
def test_empty_queue(t, floor, phase, next_event_s):
    model = model_at(0)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    model.add(Request("R2", 0.0, 9, 12), 0.0)  # the report says that this one is gone too
    model.update(t, report(t, floor, (), persons=0))
    assert (model.riders, model.waiting, model.queue, model.phase) == ([], [], (), phase)
    assert model.next_event_s == (None if next_event_s is None else pytest.approx(next_event_s, abs=0.005))
    model.update(100.0, report(100.0, floor, ()))
    assert (model.phase, model.next_event_s) == (IDLE, None)
    model.add(Request("R3", 100.0, floor, 0), 100.0)  # it stands at the reported floor
    assert model.next_event_s == 102.0


def test_riders_for_both_directions_both_leave():
    """A wrong guess: nobody real rides away from their floor. The model must not pass both floors forever."""
    model = model_at(5)
    model.riders = [Request("R1", 0.0, 3, 9), Request("R2", 0.0, 7, 0)]
    model.direction = 1
    model.update(0.0, report(0.0, 5, (9, 0)))
    model._plan(0.0)
    left = []
    for _ in range(6):  # two trips, of 3 events each
        left += ids(model.step()[0])
    assert (sorted(left), model.next_event_s) == (["R1", "R2"], None)


@pytest.mark.parametrize("early", [pytest.param(0.0, id="same time"), pytest.param(1e-12, id="float error")])
def test_doors_that_open_at_once(early):
    """With door_open_s = 0 the doors open at the moment of arrival. The report proves it, so the stop is not lost."""
    model = ElevatorModel(replace(make_spec(ALL), initial_floor=0, max_persons=1, door_open_s=0.0))
    model.add(Request("R1", 0.0, 0, 9), 0.0)
    model.add(Request("R2", 0.0, 5, 9), 0.0)
    model.update(4.0, report(4.0, 0, (5, 9), persons=1))
    arrival = model.next_event_s
    t = arrival - early
    model.update(t, report(t, 5, (9,), persons=1))  # R2 is left behind and calls again
    assert (ids(model.riders), ids(model.waiting), model.queue, model.phase) == (["R1"], [], (9,), OPEN)
    assert model.next_event_s == pytest.approx(arrival + 2.5)  # nobody boards, the doors close


def test_event_at_the_time_of_the_request_has_not_happened():
    """A request comes before an elevator event at the same time: the floor is still first in the queue."""
    model = ElevatorModel(replace(make_spec(ALL), initial_floor=0, door_open_s=0.0))
    model.add(Request("R1", 0.0, 5, 9), 0.0)
    arrival = model.next_event_s
    model.update(arrival, report(arrival, 5, (5, 9), persons=0))
    assert ids(model.waiting) == ["R1"]
    model.add(Request("R2", arrival, 5, 9), arrival)
    model.step()
    assert ids(model.step()[1]) == ["R1", "R2"]


@pytest.mark.parametrize(
    "calls, src, dst, expected",
    [
        pytest.param([], 5, 9, False, id="empty elevator"),
        pytest.param([(0, 9)], 5, 9, True, id="the only place is taken"),
        pytest.param([(0, 5)], 5, 9, False, id="who leaves at src makes room"),
        pytest.param([(5, 9)], 5, 9, True, id="assigned before"),
        pytest.param([(0, 9)], 5, 2, False, id="the other way: picked up after 9"),
    ],
)
def test_expected_full(calls, src, dst, expected):
    model = model_at(0, max_persons=1)
    for n, (start, end) in enumerate(calls):
        model.add(Request(f"R{n}", 0.0, start, end), 0.0)
    before = (ids(model.riders), ids(model.waiting), model.queue, model.next_event_s)
    assert model.expected_full(Request("New", 0.0, src, dst)) is expected
    assert (ids(model.riders), ids(model.waiting), model.queue, model.next_event_s) == before


def test_full_at_the_floor_of_the_call():
    """After the doors opened at `src`, a full elevator counts as full, although it will come back empty."""
    model = model_at(0, max_persons=1)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    model.update(3.0, report(3.0, 0, (5,)))
    assert model.expected_full(Request("R2", 3.0, 0, 5))


def test_expected_full_ends(monkeypatch):
    """The run forward always ends. The limit is high enough for a long queue, and stops an endless one."""
    model = model_at(0, max_persons=100)
    for n in range(60):
        model.add(Request(f"R{n}", 0.0, (n * 7) % 20, (n * 7 + 1 + n % 18) % 20), 0.0)
    for src in range(20):
        for dst in (src - 1, src + 1):
            assert not model.expected_full(Request("New", 0.0, src, dst))
    steps = []
    monkeypatch.setattr(ElevatorModel, "step", lambda self: steps.append(1) or ([], [], []))
    assert model.expected_full(Request("New", 0.0, 3, 4))  # nobody ever boards
    assert len(steps) == 6 * (61 + 1) + 3


def test_added_time_of_an_idle_elevator():
    """By hand: doors 2.0, boarding and closing 3.7, travel 8.92, doors 2.0. The time of the call does not matter."""
    model = model_at(0)
    model.update(10.0, report(10.0, 0, ()))
    assert added_time(model, Request("R1", 10.0, 0, 5)) == pytest.approx(16.62, abs=0.005)


def test_added_time_counts_the_extra_door_cycle():
    """TC-45 b: R2 calls after the doors opened. R1 is delayed by 5.70 and R2 needs 19.82."""
    model = model_at(0)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    model.update(2.5, report(2.5, 0, (5,), persons=1))
    assert added_time(model, Request("R2", 2.5, 0, 5)) == pytest.approx(25.52, abs=0.005)


def test_finish_sum_counts_who_is_left_behind():
    """D20: with one place, R2 calls again and arrives at 45.85, as in TC-29. The model itself does not change."""
    model = model_at(0, max_persons=1)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    before = (ids(model.waiting), model.queue, model.next_event_s)
    assert model.finish_sum(Request("R2", 0.0, 0, 5)) == pytest.approx(16.62 + 45.85, abs=0.01)
    assert (ids(model.waiting), model.queue, model.next_event_s) == before


def test_finish_sum_ignores_unknown_persons():
    """The report has one person more than the model. Nobody knows where they leave: they must not fill the cabin."""
    model = model_at(0, max_persons=1)
    model.update(0.0, report(0.0, 0, (), persons=1))
    assert model.finish_sum(Request("R1", 0.0, 0, 5)) == pytest.approx(16.62, abs=0.005)


def test_finish_sum_ends(monkeypatch):
    """An endless run stops at the limit, and everyone who is left counts as finished then."""
    model = model_at(0)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    steps = []
    monkeypatch.setattr(ElevatorModel, "step", lambda self: steps.append(1) or ([], [], []))
    assert model.finish_sum() == 2.0
    assert len(steps) == 3 * (1 + 2) ** 2


@pytest.mark.parametrize(
    "served, floors, persons, src, dst, expected",
    [
        pytest.param([ALL, ALL], [0, 8], [0, 0], 6, 1, "E2", id="smallest increase"),
        pytest.param([ALL, ALL], [8, 4], [0, 0], 6, 1, "E1", id="tie, first in the configuration"),
        pytest.param([ALL, (0, 6)], [20, 6], [0, 0], 6, 1, "E1", id="the best one does not stop at dst"),
        pytest.param([ALL, (0, 6)], [20, 6], [0, 0], 1, 6, "E1", id="the best one does not stop at src"),
        pytest.param([ALL, ALL], [0, 8], [0, 13], 6, 1, "E1", id="the best one is expected full"),
        pytest.param([ALL, ALL], [0, 8], [13, 13], 6, 1, "E2", id="all expected full, the best anyway"),
    ],
)
def test_insertion(served, floors, persons, src, dst, expected):
    """TC-22."""
    specs = tuple(replace(make_spec(f), id=f"E{i}") for i, f in enumerate(served, start=1))
    allocator = InsertionAllocator()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    states = [ElevatorState(s.id, 0.0, floor, (), n) for s, floor, n in zip(specs, floors, persons)]
    assert allocator.allocate(Request("R1", 0.0, src, dst), states) == Response("R1", expected)


def test_insertion_looks_at_the_passengers_it_has():
    """E1 is nearer to R2, but it goes up to 20 with R1 first."""
    specs = tuple(replace(make_spec(ALL), id=f"E{i}") for i in (1, 2))
    allocator = InsertionAllocator()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    idle = [ElevatorState("E1", 0.0, 5), ElevatorState("E2", 0.0, 8)]
    assert allocator.allocate(Request("R1", 0.0, 5, 20), idle).elevator_id == "E1"
    busy = [ElevatorState("E1", 1.0, 5, (5, 20)), ElevatorState("E2", 1.0, 8)]
    assert allocator.allocate(Request("R2", 1.0, 6, 0), busy).elevator_id == "E2"


def allocator_of(kind, *served, max_persons=13):
    """An allocator that has received a building with one elevator for each item of `served`."""
    specs = tuple(replace(make_spec(f), id=f"E{i}", max_persons=max_persons) for i, f in enumerate(served, start=1))
    allocator = kind()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    return allocator


def test_pickup_time_of_an_idle_elevator():
    """By hand: 5 floors take 8.92, and the doors 2.0. The call is at 10."""
    model = model_at(0)
    model.update(10.0, report(10.0, 0, ()))
    assert pickup_time(model, Request("R1", 10.0, 5, 9)) == pytest.approx(20.92, abs=0.005)


def test_pickup_time_counts_the_stops_on_the_way():
    """By hand: doors 2.0, boarding and closing 3.7, 5 floors 8.92, doors 2.0. The model itself does not change."""
    model = model_at(0)
    model.add(Request("R1", 0.0, 0, 9), 0.0)
    before = (ids(model.waiting), model.queue, model.next_event_s)
    assert pickup_time(model, Request("R2", 0.0, 5, 9)) == pytest.approx(16.62, abs=0.005)
    assert (ids(model.waiting), model.queue, model.next_event_s) == before


def test_pickup_time_of_who_is_left_behind():
    """D20: with one place, R2 calls again in the same elevator."""
    model = model_at(0, max_persons=1)
    model.add(Request("R1", 0.0, 0, 5), 0.0)
    # R1 arrives at 16.62; leaving and closing 3.7; back to floor 0 in 8.92; doors 2.0
    assert pickup_time(model, Request("R2", 0.0, 0, 5)) == pytest.approx(31.23, abs=0.01)


def test_pickup_time_ends(monkeypatch):
    """An endless run stops at the limit, and this elevator is then the last choice."""
    model = model_at(0)
    monkeypatch.setattr(ElevatorModel, "step", lambda self: ([], [], []))
    assert pickup_time(model, Request("R1", 0.0, 0, 5)) == float("inf")


@pytest.mark.parametrize(
    "served, floors, persons, src, dst, expected",
    [
        pytest.param([ALL, ALL], [0, 8], [0, 0], 6, 1, "E2", id="earliest pickup"),
        pytest.param([ALL, ALL], [8, 4], [0, 0], 6, 1, "E1", id="tie, first in the configuration"),
        pytest.param([ALL, (0, 6)], [20, 6], [0, 0], 6, 1, "E1", id="the earliest does not stop at dst"),
        pytest.param([ALL, (0, 6)], [20, 6], [0, 0], 1, 6, "E1", id="the earliest does not stop at src"),
        pytest.param([ALL, ALL], [0, 8], [0, 13], 6, 1, "E1", id="the earliest is expected full"),
        pytest.param([ALL, ALL], [0, 8], [13, 13], 6, 1, "E2", id="all expected full, the earliest anyway"),
    ],
)
def test_scan_eta(served, floors, persons, src, dst, expected):
    """TC-58."""
    allocator = allocator_of(ScanEtaAllocator, *served)
    states = [ElevatorState(f"E{i}", 0.0, floor, (), n) for i, (floor, n) in enumerate(zip(floors, persons), start=1)]
    assert allocator.allocate(Request("R1", 0.0, src, dst), states) == Response("R1", expected)


def test_scan_eta_follows_the_sweep():
    """TC-58: E1 is nearer to R2, but its sweep goes up to 20 first, away from R2."""
    allocator = allocator_of(ScanEtaAllocator, ALL, ALL)
    idle = [ElevatorState("E1", 0.0, 5), ElevatorState("E2", 0.0, 8)]
    assert allocator.allocate(Request("R1", 0.0, 5, 20), idle).elevator_id == "E1"
    busy = [ElevatorState("E1", 1.0, 5, (5, 20)), ElevatorState("E2", 1.0, 8)]
    assert allocator.allocate(Request("R2", 1.0, 6, 0), busy).elevator_id == "E2"


@pytest.mark.parametrize("kind, expected", [(ScanEtaAllocator, "E1"), (InsertionAllocator, "E2")])
def test_scan_eta_ignores_the_delay_of_the_others(kind, expected):
    """TC-58: E1 comes first (12.55 against 14.67), but two more stops delay its two passengers."""
    allocator = allocator_of(kind, ALL, ALL)
    for n in (1, 2):
        states = [ElevatorState("E1", 0.0, 5, (5, 20) if n == 2 else ()), ElevatorState("E2", 0.0, -2)]
        assert allocator.allocate(Request(f"R{n}", 0.0, 5, 20), states).elevator_id == "E1"
    states = [ElevatorState("E1", 0.0, 5, (5, 20)), ElevatorState("E2", 0.0, -2)]
    assert allocator.allocate(Request("R3", 0.0, 6, 7), states).elevator_id == expected


def test_estimate_close():
    """TC-23: one elevator, std = 0, all calls at 0. The estimate is the simulated sum, also with a full elevator."""
    retries = 0
    for seed in range(50):
        rng = random.Random(seed)
        boarding = BoardingTime(1.2, 0, 0)
        spec = replace(make_spec(ALL), initial_floor=rng.randint(0, 7), max_persons=rng.randint(1, 3), boarding_time_s=boarding)
        requests = [Request(f"R{n}", 0.0, *rng.sample(range(8), 2)) for n in range(8)]
        model = ElevatorModel(spec)
        for request in requests:
            model.add(request, 0.0)
        rows = Simulation(SimulationConfig(1, Building("B", ALL, (spec,))), NearestAllocator()).run(requests).rows
        assert model.finish_sum() == pytest.approx(sum(r["time_s"] for r in rows if r["event"] == "DROPOFF"), abs=1e-6)
        retries += sum(r["event"] == "ASSIGN" for r in rows) - len(requests)
    assert retries > 50  # the runs really have full elevators

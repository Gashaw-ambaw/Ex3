# Tests for plan_stops: the stop-order rule of EDD section 3 (D7, D16, D17).
# Also TC-20: the allocator's copies of the rule and of the formulas agree with the Simulator (D14).
import random
from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_model import make_spec

from elevator_sim.allocation import elevator_model
from elevator_sim.model.request import Request
from elevator_sim.sim import motion
from elevator_sim.sim.elevator import Elevator, Passenger
from elevator_sim.sim.stop_order import plan_stops

UP, DOWN = 1, -1


def trips(*pairs):
    """Passengers as (src, dst) pairs."""
    return [SimpleNamespace(src=src, dst=dst) for src, dst in pairs]


@pytest.mark.parametrize(
    "position, direction, riders, waiting, blocked, expected",
    [
        pytest.param(0, UP, [], [], None, (), id="nothing to do"),
        pytest.param(5, UP, [], [(9, 2)], None, (9, 2), id="idle, one call above going down"),
        pytest.param(5, UP, [], [(5, 9)], None, (5, 9), id="idle, call at the floor"),
        pytest.param(5, DOWN, [], [(2, 7)], None, (2, 7), id="idle, one call below going up"),
        pytest.param(2, UP, [(0, 8)], [(4, 6)], None, (4, 6, 8), id="pass 1, same direction on the way"),
        pytest.param(2, UP, [(0, 8)], [(6, 3)], None, (8, 6, 3), id="pass 2, other direction"),
        pytest.param(4, UP, [(0, 8)], [(2, 6)], None, (8, 2, 6), id="pass 3, same direction but behind"),
        pytest.param(4, UP, [(0, 8)], [(2, 6), (7, 1)], None, (8, 7, 1, 2, 6), id="all three passes"),
        pytest.param(0, UP, [(0, 5)], [(2, 5), (2, 7)], None, (2, 5, 7), id="shared floors are not repeated"),
        pytest.param(3, UP, [(0, 5)], [(5, 1)], None, (5, 1), id="end of pass 1 is start of pass 2"),
        pytest.param(5, UP, [], [(4, 1), (1, 7)], None, (4, 1, 7), id="end of pass 2 is start of pass 3"),
        pytest.param(0, UP, [(0, 5)], [(0, 5)], None, (0, 5), id="later call at the floor, cabin not full"),
        pytest.param(0, UP, [(0, 5)], [(0, 5)], 0, (5, 0, 5), id="blocked floor counts as behind"),
        pytest.param(5, UP, [(5, 9)], [(5, 0)], None, (9, 5, 0), id="other direction at the floor waits"),
        pytest.param(10, UP, [(0, 12)], [(0, 20), (15, 10)], None, (12, 15, 10, 0, 20), id="only src and dst floors"),
        pytest.param(6, UP, [], [(9, 2), (6, 12)], None, (6, 12, 9, 2), id="TC-44 a, can still stop at 6"),
        pytest.param(7, UP, [], [(9, 2), (6, 12)], None, (9, 2, 6, 12), id="TC-44 a, 6 is passed"),
        pytest.param(9, UP, [], [(9, 2), (12, 15)], None, (12, 15, 9, 2), id="TC-44 c, braking for 9"),
        # The same rule going down, with negative floors.
        pytest.param(1, DOWN, [(3, -2)], [(0, -1)], None, (0, -1, -2), id="down, pass 1"),
        pytest.param(1, DOWN, [(3, -2)], [(-1, 2), (2, 0)], None, (-2, -1, 2, 0), id="down, all three passes"),
        pytest.param(0, DOWN, [(0, -2)], [(0, -2)], 0, (-2, 0, -2), id="down, blocked"),
    ],
)
def test_plan_stops(position, direction, riders, waiting, blocked, expected):
    assert plan_stops(position, direction, trips(*riders), trips(*waiting), blocked) == expected


def test_order_of_passengers_does_not_matter():
    waiting = trips((2, 6), (7, 1), (5, 9), (6, 0))
    first = plan_stops(4, UP, trips((0, 8)), waiting)
    assert plan_stops(4, UP, trips((0, 8)), waiting[::-1]) == first


def test_copies_agree():
    """TC-20: the allocator's copy gives the same stops as the Simulator's, on fixed seeds (D14)."""
    for seed in range(2000):
        rng = random.Random(seed)
        position, direction = rng.randint(-3, 12), rng.choice([UP, DOWN])
        riders = trips(*(rng.sample(range(-3, 13), 2) for _ in range(rng.randint(0, 4))))
        waiting = trips(*(rng.sample(range(-3, 13), 2) for _ in range(rng.randint(0, 5))))
        blocked = rng.choice([None, position, rng.randint(-3, 12)])
        arguments = (position, direction, riders, waiting, blocked)
        assert elevator_model.plan_stops(*arguments) == plan_stops(*arguments), seed


def test_copies_of_the_formulas_agree():
    for seed in range(2000):
        rng = random.Random(seed)
        d, v, a = rng.randint(1, 20), rng.uniform(0.3, 3), rng.uniform(0.1, 2)
        t = rng.uniform(0, 1.2 * motion.travel_time(d, v, a))
        assert elevator_model.travel_time(d, v, a) == motion.travel_time(d, v, a)
        assert elevator_model.min_stop_distance(t, d, v, a) == motion.min_stop_distance(t, d, v, a)
        assert elevator_model.is_braking(t, d, v, a) == motion.is_braking(t, d, v, a)
        start, way, distance = rng.randint(-3, 12), rng.choice([UP, DOWN]), rng.uniform(0, 20)
        assert elevator_model.first_stop_floor(start, way, distance) == motion.first_stop_floor(start, way, distance)
        times = [1.2] * rng.randint(0, 5)
        assert elevator_model.stop_time(2.0, 2.5, len(times), 1.2) == pytest.approx(motion.stop_time(2.0, 2.5, times))


def test_model_follows_the_simulator():
    """With the mean boarding time everywhere, the model and the simulated elevator stay the same."""
    for seed in range(200):
        rng = random.Random(seed)
        spec = replace(make_spec(tuple(range(-3, 13))), initial_floor=rng.randint(-3, 12), max_persons=rng.randint(1, 3))
        real, model, t = Elevator(spec), elevator_model.ElevatorModel(spec), 0.0
        for n in range(20):
            t += rng.choice([0, rng.uniform(0, 5), rng.uniform(0, 40)])
            while real.next_event_s is not None and real.next_event_s < t:
                real.step(real.next_event_s)
            state = real.state(t)
            model.update(t, state if rng.random() < 0.5 else replace(state, persons=None))
            assert (model.phase, model.queue, model.direction) == (real.phase, real.queue, real.direction), (seed, n)
            assert model.next_event_s == (None if real.next_event_s is None else pytest.approx(real.next_event_s))
            assert [p.request_id for p in model.riders] == [p.request_id for p in real.riders], (seed, n)
            assert [p.request_id for p in model.waiting] == [p.request_id for p in real.waiting], (seed, n)
            src, dst = rng.sample(range(-3, 13), 2)
            real.add(Passenger(f"R{n}", src, dst, spec.boarding_time_s.mean), t)
            model.add(Request(f"R{n}", t, src, dst), t)

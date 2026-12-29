# Tests for boarding_time: repeatable, not dependent on the order, never below the minimum (D6).
from dataclasses import replace

import pytest
from test_model import make_spec

from elevator_sim.model.elevator import BoardingTime
from elevator_sim.sim.boarding import boarding_time

IDS = [f"R{n}" for n in range(1, 201)]


def spec_with(mean, std, minimum):
    return replace(make_spec(), boarding_time_s=BoardingTime(mean=mean, std=std, min=minimum))


def test_same_value_in_any_order():
    spec = spec_with(1.2, 0.3, 0.3)
    forward = {i: boarding_time(42, i, spec) for i in IDS}
    backward = {i: boarding_time(42, i, spec) for i in reversed(IDS)}
    assert forward == backward


def test_seed_and_id_change_the_value():
    spec = spec_with(1.2, 0.3, 0.3)
    values = {boarding_time(42, "R5", spec), boarding_time(43, "R5", spec), boarding_time(42, "R5-2", spec)}
    assert len(values) == 3


def test_std_zero_gives_the_mean():
    assert boarding_time(42, "R1", spec_with(1.2, 0, 0.3)) == 1.2


def test_never_below_min():
    """With a large std many draws are below min, and all of them become exactly min."""
    values = [boarding_time(42, i, spec_with(1.2, 5.0, 0.3)) for i in IDS]
    assert min(values) == 0.3
    assert max(values) > 1.2


def test_draws_follow_mean_and_std():
    values = [boarding_time(42, i, spec_with(10.0, 1.0, 0.0)) for i in IDS]
    mean = sum(values) / len(values)
    std = (sum((x - mean) ** 2 for x in values) / len(values)) ** 0.5
    assert mean == pytest.approx(10.0, abs=0.3)
    assert std == pytest.approx(1.0, abs=0.2)


def test_known_value():
    """A fixed number, so a change of the draw (or another system) is noticed."""
    assert boarding_time(42, "R1", spec_with(1.2, 0.3, 0.3)) == pytest.approx(0.7338633035884035)

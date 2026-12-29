# Tests for the motion formulas: travel, position, braking, whole floors and stop time.
# V and A are the values of contract 12. Expected numbers are by hand.
from math import sqrt

import pytest

from elevator_sim.sim.motion import (
    distance_after,
    first_stop_floor,
    is_braking,
    last_whole_floor,
    min_stop_distance,
    stop_time,
    travel_time,
)

V, A = 0.8, 0.3


@pytest.mark.parametrize(
    "distance, expected",
    [
        (7, 11.4167),  # 7/0.8 + 0.8/0.3, reaches full speed
        (1, 2 * sqrt(1 / 0.3)),  # never reaches full speed
        (0, 0),
    ],
)
def test_travel_time(distance, expected):
    assert travel_time(distance, V, A) == pytest.approx(expected, abs=0.0001)


def test_travel_time_is_continuous_at_full_speed():
    """At d = v*v/a both formulas give the same time."""
    limit = V * V / A
    assert travel_time(limit - 1e-9, V, A) == pytest.approx(travel_time(limit + 1e-9, V, A), abs=1e-6)


@pytest.mark.parametrize(
    "t, expected",
    [
        (0, 0),
        (2, 0.6),  # speeding up: 0.3 * 2*2 / 2
        (5, 0.8 * 5 - 0.8 * 0.8 / 0.6),  # full speed
        (11.416666666666666 - 2, 6.4),  # slowing down, 2 s before the end
    ],
)
def test_distance_after_long_trip(t, expected):
    assert distance_after(t, 7, V, A) == pytest.approx(expected)


def test_distance_after_short_trip():
    """One floor: half the way at half the time, with no full speed."""
    assert distance_after(travel_time(1, V, A) / 2, 1, V, A) == pytest.approx(0.5)


def test_distance_is_exact_at_rest():
    """From the arrival on, the distance is the whole number itself, not 4.9999."""
    for distance in range(23):
        end = travel_time(distance, V, A)
        assert distance_after(end, distance, V, A) == distance
        assert distance_after(end + 100, distance, V, A) == distance


@pytest.mark.parametrize(
    "t, expected",
    [
        (0, 0),
        (1, 0.3),  # speeding up: 0.3 * 1*1
        (4, 3.2),  # full speed: 0.8 * 4
        (6, 4),  # already braking for the target, 4 floors away
    ],
)
def test_min_stop_distance(t, expected):
    assert min_stop_distance(t, 4, V, A) == pytest.approx(expected)


@pytest.mark.parametrize(
    "position, direction, expected",
    [
        (4.6, 1, 4),
        (4.6, -1, 5),
        (-1.4, 1, -2),
        (-1.4, -1, -1),
        (-0.5, 1, -1),
        (-0.5, -1, 0),
        (5, 0, 5),
        (-2, 0, -2),
    ],
)
def test_last_whole_floor(position, direction, expected):
    assert last_whole_floor(position, direction) == expected


@pytest.mark.parametrize("floor", [-2, -1, 0, 5])
@pytest.mark.parametrize("direction", [1, 0, -1])
@pytest.mark.parametrize("error", [1e-12, -1e-12])
def test_last_whole_floor_ignores_rounding(floor, direction, error):
    assert last_whole_floor(floor + error, direction) == floor


@pytest.mark.parametrize(
    "t, expected",
    [(1, 6), (1.8, 6), (1.9, 7), (5, 9), (6, 9)],
)
def test_first_stop_floor_of_tc_44(t, expected):
    """The elevator of TC-44 goes from 5 to 9. It can stop at 6 until sqrt(1/0.3) = 1.826 s."""
    assert first_stop_floor(5, 1, min_stop_distance(t, 4, V, A)) == expected


@pytest.mark.parametrize("start, direction", [(-2, 1), (0, 1), (20, -1), (3, -1)])
def test_exact_braking_moment_can_still_stop(start, direction):
    """At the exact moment of braking for a floor, that floor is still possible. Just after, it is not."""
    for floors in range(1, 22):
        braking = sqrt(floors / A) if floors <= V * V / A else floors / V
        at_moment = min_stop_distance(braking, 22, V, A)
        just_after = min_stop_distance(braking + 1e-6, 22, V, A)
        assert first_stop_floor(start, direction, at_moment) == start + direction * floors
        assert first_stop_floor(start, direction, just_after) == start + direction * (floors + 1)


def test_exact_braking_moment_after_a_long_run():
    """The time since departure is a difference of large numbers, so it has a rounding error."""
    departure = 98765.4321
    for floors in range(1, 22):
        braking = sqrt(floors / A) if floors <= V * V / A else floors / V
        elapsed = (departure + braking) - departure
        assert first_stop_floor(0, 1, min_stop_distance(elapsed, 22, V, A)) == floors


def test_is_braking():
    """Braking for a floor starts just after the exact moment, also with a rounding error in the time."""
    for floors in range(1, 22):
        braking = sqrt(floors / A) if floors <= V * V / A else floors / V
        elapsed = (98765.4321 + braking) - 98765.4321
        assert not is_braking(braking, floors, V, A)
        assert not is_braking(elapsed, floors, V, A)
        assert is_braking(braking + 1e-6, floors, V, A)


@pytest.mark.parametrize(
    "boarding_times, expected",
    [([], 4.5), ([1.2], 5.7), ([1.2, 1.2], 6.9), ([1.0, 1.5], 7.0)],
)
def test_stop_time(boarding_times, expected):
    """Doors 2.0 and 2.5 (contract 12), and each passenger's own time."""
    assert stop_time(2.0, 2.5, boarding_times) == pytest.approx(expected)

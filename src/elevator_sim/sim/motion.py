"""Motion formulas of one elevator (contract 7, EDD section 5).

Pure functions. Distances are in floors, `v` is the maximum speed and `a` the acceleration.
"""
from __future__ import annotations

from collections.abc import Iterable
from math import ceil, floor, sqrt

ROUNDING = 1e-9  # floors; hides float errors such as 4.999999999999999 instead of 5


def travel_time(d: float, v: float, a: float) -> float:
    """Seconds to travel `d` floors from rest to rest."""
    if d <= v * v / a:  # never reaches full speed
        return 2 * sqrt(d / a)
    return d / v + v / a


def distance_after(t: float, d: float, v: float, a: float) -> float:
    """Floors travelled `t` seconds after departure, on a trip of `d` floors. Exactly `d` from the arrival on."""
    total = travel_time(d, v, a)
    if t >= total:
        return d
    ramp = min(v / a, sqrt(d / a))  # seconds of speeding up, the same as of slowing down
    if t <= ramp:
        return a * t * t / 2
    if t >= total - ramp:
        return d - a * (total - t) ** 2 / 2
    return a * ramp * ramp / 2 + v * (t - ramp)


def _shortest_trip(t: float, v: float, a: float) -> float:
    """Distance travelled in `t` seconds plus the braking distance, before any braking starts."""
    return a * t * t if t <= v / a else v * t


def min_stop_distance(t: float, d: float, v: float, a: float) -> float:
    """Shortest trip that is still possible `t` seconds after departure for `d` floors.

    After braking for `d` starts, it stays `d`.
    """
    return min(d, _shortest_trip(t, v, a))


def is_braking(t: float, d: float, v: float, a: float) -> bool:
    """True if braking for a trip of `d` floors has started. At the exact moment it is still False."""
    return _shortest_trip(t, v, a) > d + ROUNDING


def last_whole_floor(position: float, direction: int) -> int:
    """The last whole floor the elevator passed (contract 8). Direction: 1 up, -1 down, 0 at rest."""
    if direction < 0:
        return ceil(position - ROUNDING)
    return floor(position + ROUNDING)


def first_stop_floor(start: int, direction: int, distance: float) -> int:
    """First floor where the elevator can still stop: `start` plus the shortest possible trip, rounded up."""
    return start + direction * ceil(distance - ROUNDING)


def stop_time(door_open_s: float, door_close_s: float, boarding_times: Iterable[float]) -> float:
    """Seconds of one stop. `boarding_times` has one value for each passenger who leaves or boards."""
    return door_open_s + sum(boarding_times) + door_close_s

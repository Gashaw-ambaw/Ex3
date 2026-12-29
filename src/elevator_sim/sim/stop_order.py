"""Stop-order rule of an elevator (EDD section 3, D7, D16). A pure function.

The allocator has its own copy of this rule on purpose (D14).
"""
from __future__ import annotations


def plan_stops(position: int, direction: int, riders, waiting, blocked: int | None = None) -> tuple[int, ...]:
    """Return the floors to stop at, in order.

    `position` is the first floor where the elevator can still stop, and `direction` is 1 (up) or -1 (down).
    `riders` and `waiting` are passengers with `src` and `dst`. A call at the `blocked` floor counts as behind.
    """
    ahead, opposite, behind = {rider.dst for rider in riders}, set(), set()
    for passenger in waiting:
        if (passenger.dst - passenger.src) * direction < 0:
            floors = opposite
        elif (passenger.src - position) * direction >= 0 and passenger.src != blocked:
            floors = ahead
        else:
            floors = behind
        floors.update((passenger.src, passenger.dst))

    stops: list[int] = []
    for floors, way in ((ahead, direction), (opposite, -direction), (behind, direction)):
        for floor in sorted(floors, reverse=way < 0):
            if not stops or stops[-1] != floor:  # the same floor between two passes is one stop
                stops.append(floor)
    return tuple(stops)

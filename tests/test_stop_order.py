# Tests for plan_stops: the stop-order rule of EDD section 3 (D7, D16, D17).
from types import SimpleNamespace

import pytest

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

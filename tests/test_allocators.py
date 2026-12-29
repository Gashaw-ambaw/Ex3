# Tests for the allocators. Nearest uses only the reported floor (P7 step 1b); "expected full" comes in step 2.
from dataclasses import replace

import pytest
from test_model import make_spec

from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import ElevatorState
from elevator_sim.model.request import Request, Response

ALL = tuple(range(-2, 21))


@pytest.mark.parametrize(
    "served, floors, src, dst, expected",
    [
        pytest.param([ALL, ALL], [0, 8], 6, 1, "E2", id="nearest floor"),
        pytest.param([ALL, ALL], [8, 4], 6, 1, "E1", id="tie, first in the configuration"),
        pytest.param([ALL, (0, 6)], [20, 6], 6, 1, "E1", id="nearest does not stop at dst"),
        pytest.param([ALL, (0, 6)], [20, 6], 1, 6, "E1", id="nearest does not stop at src"),
        pytest.param([ALL, ALL], [3, -2], -1, 5, "E2", id="negative floors"),
    ],
)
def test_nearest(served, floors, src, dst, expected):
    specs = tuple(replace(make_spec(f), id=f"E{i}") for i, f in enumerate(served, start=1))
    allocator = NearestAllocator()
    allocator.init(SimulationConfig(seed=1, building=Building("B", ALL, specs)))
    # A long queue at every elevator does not matter: Nearest looks at the floor only.
    states = [ElevatorState(s.id, 0.0, floor, (9, 3), persons=1) for s, floor in zip(specs, floors)]
    assert allocator.allocate(Request("R1", 0.0, src, dst), states) == Response("R1", expected)

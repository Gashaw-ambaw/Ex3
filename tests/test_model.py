# Tests for the model data classes: stops_at, floor_set, and that fields cannot be changed.
from dataclasses import FrozenInstanceError

import pytest

from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import BoardingTime, ElevatorSpec, ElevatorState
from elevator_sim.model.request import Request, Response


def make_spec(floors=(0, 10, 11)):
    """Build an elevator spec for tests. Only the floors change."""
    return ElevatorSpec(
        id="E1",
        floors=floors,
        initial_floor=floors[0],
        max_weight_kg=1000,
        max_persons=13,
        door_open_s=2.0,
        door_close_s=2.5,
        max_speed_floors_per_s=0.8,
        acceleration_floors_per_s2=0.3,
        boarding_time_s=BoardingTime(mean=1.2, std=0.3, min=0.3),
    )


def test_stops_at():
    spec = make_spec((0, 10, 11))
    assert spec.stops_at(10)
    assert not spec.stops_at(5)


def test_floor_set_and_elevators():
    spec = make_spec()
    building = Building(name="B", floors=(-1, 0, 10, 11), elevators=(spec,))
    config = SimulationConfig(seed=42, building=building)
    assert config.floor_set() == {-1, 0, 10, 11}
    assert config.elevators == (spec,)


@pytest.mark.parametrize(
    "obj, field",
    [
        (make_spec(), "initial_floor"),
        (ElevatorState(elevator_id="E1", time_s=0.0, floor=0), "floor"),
        (Request(request_id="R1", time_s=0.0, src=0, dst=1), "src"),
        (Response(request_id="R1", elevator_id="E1"), "elevator_id"),
    ],
)
def test_model_objects_are_immutable(obj, field):
    with pytest.raises(FrozenInstanceError):
        setattr(obj, field, 5)

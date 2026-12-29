# Tests for load_config: schema, non-finite numbers and the contract section 13 rules.
import json
from pathlib import Path

import pytest

from elevator_sim.formats.config_loader import check_request_floors, load_config
from elevator_sim.model.request import Request

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"


def example() -> dict:
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def write(tmp_path: Path, text: str) -> Path:
    """Save text as a config file in a temporary folder."""
    path = tmp_path / "bad.json"
    path.write_text(text, encoding="utf-8")
    return path


def error_of(path: Path) -> str:
    """Load a bad config and return the error message."""
    with pytest.raises(ValueError) as error:
        load_config(path)
    return str(error.value)


# Each of the next functions breaks one thing in a copy of the example config.
def missing_key(config):
    del config["building"]["elevators"][0]["max_persons"]


def wrong_type(config):
    config["building"]["elevators"][0]["max_persons"] = "many"


def extra_key(config):
    config["building"]["color"] = "red"


@pytest.mark.parametrize(
    "break_it, key, detail",
    [
        (missing_key, "building.elevators[0]", "'max_persons' is a required property"),
        (wrong_type, "building.elevators[0].max_persons", "'many' is not of type 'integer'"),
        (extra_key, "building", "'color' was unexpected"),
    ],
)
def test_schema_errors(tmp_path, break_it, key, detail):
    config = example()
    break_it(config)
    message = error_of(write(tmp_path, json.dumps(config)))
    assert f"bad.json: {key}: schema: " in message
    assert detail in message


def test_broken_json(tmp_path):
    message = error_of(write(tmp_path, '{"seed": 42,'))
    assert "bad.json: invalid JSON: " in message
    assert "line 1" in message


@pytest.mark.parametrize("token", ["NaN", "Infinity", "-Infinity", "1e400"])
def test_non_finite_numbers(tmp_path, token):
    # The token is put into the text directly, to test exactly what a person could type.
    text = EXAMPLE.read_text(encoding="utf-8").replace('"door_open_s": 2.0', f'"door_open_s": {token}')
    assert token in text
    message = error_of(write(tmp_path, text))
    assert "bad.json: building.elevators[0].door_open_s: " in message
    assert "not a finite number" in message


def inverted_building_range(config):
    config["building"]["floors"] = {"min": 20, "max": -2}


def inverted_elevator_range(config):
    config["building"]["elevators"][0]["floors"] = {"min": 20, "max": -2}


def repeated_id(config):
    config["building"]["elevators"][1]["id"] = "E1"


def floor_outside_building(config):
    config["building"]["elevators"][1]["floors"] = [0, 10, 25]


def initial_floor_not_served(config):
    config["building"]["elevators"][1]["initial_floor"] = 5


def boarding_min_above_mean(config):
    config["building"]["elevators"][0]["boarding_time_s"]["min"] = 2.0


def lobby_outside_building(config):
    config["building"]["metadata"]["lobby_floor"] = 99


@pytest.mark.parametrize(
    "break_it, key, rule",
    [
        (inverted_building_range, "building.floors", 4),
        (inverted_elevator_range, "building.elevators[0].floors", 4),
        (repeated_id, "building.elevators[1].id", 1),
        (floor_outside_building, "building.elevators[1].floors", 2),
        (initial_floor_not_served, "building.elevators[1].initial_floor", 3),
        (boarding_min_above_mean, "building.elevators[0].boarding_time_s", 5),
        (lobby_outside_building, "building.metadata.lobby_floor", 7),
    ],
)
def test_config_rules(tmp_path, break_it, key, rule):
    config = example()
    break_it(config)
    message = error_of(write(tmp_path, json.dumps(config)))
    assert f"bad.json: {key}: rule {rule}: " in message


def test_load_example():
    config = load_config(EXAMPLE)
    assert config.seed == 42
    assert config.building.floors == tuple(range(-2, 21))
    e1, e2 = config.elevators
    assert (e1.id, e2.id) == ("E1", "E2")
    assert e1.stops_at(5) and not e2.stops_at(5)
    assert e2.boarding_time_s.mean == 1.0
    assert config.building.metadata.lobby_floor == 0


def test_load_without_metadata(tmp_path):
    data = example()
    del data["building"]["metadata"]
    del data["building"]["address"]
    config = load_config(write(tmp_path, json.dumps(data)))
    assert config.building.metadata is None
    assert config.building.address is None


def test_whole_floats_become_int(tmp_path):
    """A value like 20.0 passes the schema, so the loader must change it to int."""
    data = example()
    data["seed"] = 42.0
    data["building"]["floors"] = {"min": -2.0, "max": 20.0}
    data["building"]["metadata"]["lobby_floor"] = 0.0
    data["building"]["metadata"]["occupants"] = 900.0
    e2 = data["building"]["elevators"][1]
    e2["floors"] = [0.0, 10.0, 11.0]
    e2["initial_floor"] = 10.0
    e2["max_persons"] = 20.0
    config = load_config(write(tmp_path, json.dumps(data)))
    metadata = config.building.metadata
    spec = config.elevators[1]
    values = [config.seed, metadata.lobby_floor, metadata.occupants, spec.initial_floor, spec.max_persons]
    values += [*config.building.floors, *spec.floors]
    assert all(type(value) is int for value in values)
    assert config.building.floors == tuple(range(-2, 21))


def split_config(tmp_path):
    """E1 stops at -2..9 and E2 at 0 and 10..20, so no elevator serves both 5 and 15."""
    data = example()
    data["building"]["elevators"][0]["floors"] = {"min": -2, "max": 9}
    return load_config(write(tmp_path, json.dumps(data)))


def test_request_floors_ok(tmp_path):
    check_request_floors(split_config(tmp_path), Request("R1", 0.0, 0, 15))


@pytest.mark.parametrize(
    "src, dst, detail",
    [
        (3, 3, "src and dst are the same floor"),
        (5, 15, "no elevator stops at both"),
        (0, 99, "no elevator stops at both"),
    ],
)
def test_request_floors_rejected(tmp_path, src, dst, detail):
    with pytest.raises(ValueError, match=f"request R1: rule 6: {detail}"):
        check_request_floors(split_config(tmp_path), Request("R1", 0.0, src, dst))


def test_load_with_bom(tmp_path):
    """Windows editors may save UTF-8 with a BOM. The file is still valid."""
    path = tmp_path / "bom.json"
    path.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8-sig")
    assert load_config(path).seed == 42

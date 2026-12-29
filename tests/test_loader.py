# Tests for the Loader: load_config (schema, non-finite numbers, contract 13 rules)
# and load_requests (contract 11 format and rule 6).
import json
from pathlib import Path

import pytest

from elevator_sim.formats.config_loader import check_request_floors, load_config, load_requests
from elevator_sim.model.request import Request

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"
SAMPLE = ROOT / "data" / "requests_sample.csv"
HEADER = "request_id,time_s,src,dst\n"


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


def write_requests(tmp_path: Path, text: str, encoding: str = "utf-8") -> Path:
    """Save text as a requests file in a temporary folder."""
    path = tmp_path / "bad.csv"
    path.write_text(text, encoding=encoding)
    return path


def requests_error(tmp_path: Path, text: str, config=None) -> str:
    """Load a bad requests file and return the error message."""
    path = write_requests(tmp_path, text)
    with pytest.raises(ValueError) as error:
        load_requests(path, config or load_config(EXAMPLE))
    return str(error.value)


def test_load_requests_ok():
    requests = load_requests(SAMPLE, load_config(EXAMPLE))
    assert [r.request_id for r in requests] == ["R1", "R2", "R3", "R4", "R5"]
    assert requests[1] == Request("R2", 5.0, -2, 7)


def test_request_src_equals_dst(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,1.0,0,7\nR2,2.0,3,3\n")
    assert "bad.csv: line 3: request R2: rule 6: src and dst are the same floor" in message


def test_request_no_elevator(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,1.0,5,15\n", split_config(tmp_path))
    assert "bad.csv: line 2: request R1: rule 6: no elevator stops at both" in message


def test_request_unknown_floor(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,1.0,0,99\n")
    assert "bad.csv: line 2: request R1: rule 6: no elevator stops at both" in message


@pytest.mark.parametrize(
    "row, detail",
    [
        ("R1,soon,0,7", "time_s 'soon' is not a number"),
        ("R1,-1.0,0,7", "time_s '-1.0' must be finite and at least 0"),
        ("R1,nan,0,7", "time_s 'nan' must be finite and at least 0"),
        ("R1,inf,0,7", "time_s 'inf' must be finite and at least 0"),
        ("R1,1.0,0.5,7", "src '0.5' is not a whole number"),
        ("R1,1.0,0,", "dst is empty"),
        (",1.0,0,7", "request_id is empty"),
        ("R1,1.0,0", "expected 4 fields, found 3"),
        ("R1,1,5,0,7", "expected 4 fields, found 5"),
    ],
)
def test_request_bad_row(tmp_path, row, detail):
    assert f"bad.csv: line 2: {detail}" in requests_error(tmp_path, HEADER + row + "\n")


@pytest.mark.parametrize("text", ["", "R1,1.0,0,7\n", "id,time,src,dst\nR1,1.0,0,7\n"])
def test_request_bad_header(tmp_path, text):
    assert "bad.csv: line 1: the header must be request_id,time_s,src,dst" in requests_error(tmp_path, text)


def test_request_repeated_id(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,1.0,0,7\nR1,2.0,0,8\n")
    assert "bad.csv: line 3: request_id 'R1' is used twice" in message


def test_request_times_not_sorted(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,2.0,0,7\nR2,1.0,0,8\n")
    assert "bad.csv: line 3: time_s 1.0 is before the previous row (2.0)" in message


def test_equal_times_order(tmp_path):
    """Equal times are sorted by request_id as text, whatever the file order is (Q-6)."""
    path = write_requests(tmp_path, HEADER + "R2,1.0,0,7\nR10,1.0,0,8\nR1,3.0,0,9\n")
    requests = load_requests(path, load_config(EXAMPLE))
    assert [r.request_id for r in requests] == ["R10", "R2", "R1"]


def test_bad_file_not_run(tmp_path):
    """One good row does not save a file with a bad row: nothing is returned."""
    message = requests_error(tmp_path, HEADER + "R1,1.0,0,7\nR2,2.0,0,x\n")
    assert "bad.csv: line 3: dst 'x' is not a whole number" in message


@pytest.mark.parametrize("end", ["\n", "\n\n\n", "  \n", "\r\n\r\n"])
def test_blank_lines_at_the_end_are_ignored(tmp_path, end):
    path = write_requests(tmp_path, HEADER + "R1,1.0,0,7\n" + end)
    assert load_requests(path, load_config(EXAMPLE)) == [Request("R1", 1.0, 0, 7)]


def test_blank_line_in_the_middle(tmp_path):
    message = requests_error(tmp_path, HEADER + "R1,1.0,0,7\n\nR2,2.0,0,8\n\n")
    assert "bad.csv: line 3: expected 4 fields, found 0" in message


def test_requests_header_only(tmp_path):
    assert load_requests(write_requests(tmp_path, HEADER), load_config(EXAMPLE)) == []


def test_requests_with_bom(tmp_path):
    path = write_requests(tmp_path, HEADER + "R1,1.0,0,7\n", encoding="utf-8-sig")
    assert load_requests(path, load_config(EXAMPLE)) == [Request("R1", 1.0, 0, 7)]


def test_requests_not_utf8(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_bytes(HEADER.encode() + b"R\xff,1.0,0,7\n")
    with pytest.raises(ValueError, match="bad.csv: not a UTF-8 file"):
        load_requests(path, load_config(EXAMPLE))


def test_unclosed_quote_in_a_large_file(tmp_path):
    """TC-09: everything after the quote is one field, larger than the csv module accepts."""
    rows = '"R0,1.0,0,5\n' + "".join(f"R{i},{i}.0,0,5\n" for i in range(1, 15001))
    assert "not a valid CSV file" in requests_error(tmp_path, HEADER + rows)

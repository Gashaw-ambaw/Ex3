# Tests for the request generator: row count, contract 11 order, floors, direction of each pattern, peak, errors.
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest
from test_model import make_spec

from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.formats.generator import generate_requests, main, write_requests
from elevator_sim.model.building import Building, BuildingMetadata, SimulationConfig
from elevator_sim.model.request import Request

EXAMPLE = Path(__file__).resolve().parents[1] / "config" / "example.config.json"
PATTERNS = ("morning", "lunch", "evening", "day")


def config_with(*served, lobby_floor=None):
    """A building with one elevator for each tuple of floors."""
    specs = tuple(replace(make_spec(floors), id=f"E{i}") for i, floors in enumerate(served, start=1))
    floors = tuple(sorted(set().union(*served)))
    return SimulationConfig(1, Building("B", floors, specs, metadata=BuildingMetadata(lobby_floor=lobby_floor)))


def share(requests, condition):
    return sum(map(condition, requests)) / len(requests)


def goes_up(request):
    return request.src <= 0 < request.dst


def goes_down(request):
    return request.dst <= 0 < request.src


@pytest.mark.parametrize("pattern", PATTERNS)
def test_generator(tmp_path, pattern):
    """TC-35: N rows, the Loader accepts the file, and it reads back the same requests in the same order."""
    out = tmp_path / "new" / "requests.csv"
    main(["--config", str(EXAMPLE), "--pattern", pattern, "--count", "100", "--out", str(out)])
    lines = out.read_bytes().decode("utf-8").split("\n")
    assert lines[0] == "request_id,time_s,src,dst" and lines[-1] == "" and len(lines) == 102
    config = load_config(EXAMPLE)
    requests = generate_requests(config, pattern, 100)
    assert load_requests(out, config) == requests
    assert [line.split(",")[0] for line in lines[1:-1]] == [r.request_id for r in requests]
    assert {r.request_id for r in requests} == {f"R{n}" for n in range(1, 101)}


def test_output_is_the_config(tmp_path):
    """TC-49: the generator does not write over its configuration."""
    config = tmp_path / "config.json"
    config.write_bytes(EXAMPLE.read_bytes())
    with pytest.raises(SystemExit, match="is also an input file"):
        main(["--config", str(config), "--pattern", "morning", "--count", "5", "--out", str(config)])
    assert config.read_bytes() == EXAMPLE.read_bytes()


@pytest.mark.parametrize(
    "text, count",
    [
        pytest.param("{}", "10", id="bad config"),
        pytest.param(EXAMPLE.read_text(encoding="utf-8"), "0", id="count 0"),
    ],
)
def test_bad_input_writes_no_file(tmp_path, text, count):
    config, out = tmp_path / "config.json", tmp_path / "requests.csv"
    config.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match="error: "):
        main(["--config", str(config), "--pattern", "morning", "--count", count, "--out", str(out)])
    assert not out.exists()


def test_equal_times_are_sorted_by_id_as_text(tmp_path):
    """Contract 11: by time, then by request_id. As text, R10 is before R2 (Q-6)."""
    out = tmp_path / "requests.csv"
    write_requests(out, [Request("R2", 5.0, 0, 7), Request("R10", 5.0, 0, 8), Request("R3", 1.5, 7, 0)])
    assert out.read_text(encoding="utf-8").splitlines()[1:] == ["R3,1.50,7,0", "R10,5.00,0,8", "R2,5.00,0,7"]


def test_generated_ties_are_in_order():
    """Many requests, so some rounded times are equal."""
    requests = generate_requests(load_config(EXAMPLE), "morning", 5000)
    assert len({r.time_s for r in requests}) < 5000
    assert requests == sorted(requests, key=lambda r: (r.time_s, r.request_id))


@pytest.mark.parametrize("pattern", PATTERNS)
def test_one_elevator_serves_the_whole_trip(pattern):
    config = config_with((-1, 0, 1, 2, 3), (0, 7, 8, 9), lobby_floor=0)
    for r in generate_requests(config, pattern, 1000):
        assert r.src != r.dst
        assert any(e.stops_at(r.src) and e.stops_at(r.dst) for e in config.elevators), r


@pytest.mark.parametrize("pattern, up, down", [("morning", 0.8, 0), ("evening", 0, 0.8), ("lunch", 0.4, 0.4)])
def test_direction(pattern, up, down):
    """80% follow the pattern. The random 20% adds a little to each direction."""
    requests = generate_requests(load_config(EXAMPLE), pattern, 5000)
    assert up - 0.03 < share(requests, goes_up) < up + 0.08
    assert down - 0.03 < share(requests, goes_down) < down + 0.08


def test_most_entrance_trips_use_the_lobby():
    """About 80% of the entrance trips start at the lobby, and the floors below it share the rest."""
    entrances = Counter(r.src for r in generate_requests(load_config(EXAMPLE), "morning", 5000) if goes_up(r))
    total = sum(entrances.values())
    assert set(entrances) == {-2, -1, 0}
    assert 0.75 < entrances[0] / total < 0.83
    assert entrances[-1] / total == pytest.approx(entrances[-2] / total, abs=0.03)


def test_peak_is_in_the_middle():
    times = [r.time_s for r in generate_requests(load_config(EXAMPLE), "morning", 3000)]
    assert 0 <= min(times) and max(times) <= 1800
    middle = sum(600 <= t <= 1200 for t in times) / 3000
    assert 0.5 < middle < 0.61  # by hand 5/9; a flat window gives 1/3


def test_day():
    """Three windows of 30 minutes, one after the other. What is left of the count goes to the first ones."""
    requests = generate_requests(load_config(EXAMPLE), "day", 3002)
    parts = [[r for r in requests if start <= r.time_s < start + 1800] for start in (0, 1800, 3600)]
    assert [len(part) for part in parts] == [1001, 1001, 1000]
    assert share(parts[0], goes_up) > 0.7 and share(parts[2], goes_down) > 0.7
    assert 0.3 < share(parts[1], goes_up) < 0.55 and 0.3 < share(parts[1], goes_down) < 0.55


@pytest.mark.parametrize("count, expected", [(1, 1), (2, 2), (3, 3), (4, 4)])
def test_small_counts(count, expected):
    assert len(generate_requests(load_config(EXAMPLE), "day", count)) == expected


@pytest.mark.parametrize(
    "floors, lobby_floor, entrances",
    [
        pytest.param((0, 1, 2, 3), None, {0}, id="no lobby_floor: floor 0"),
        pytest.param((2, 3, 4, 5), None, {2}, id="no lobby_floor and no floor 0: the lowest"),
        pytest.param((0, 1, 2, 3), 1, {0, 1}, id="lobby_floor and the floor below"),
    ],
)
def test_entrance(floors, lobby_floor, entrances):
    config = config_with(floors, lobby_floor=lobby_floor)
    requests = generate_requests(config, "morning", 1000)
    lobby = max(entrances)
    assert share(requests, lambda r: r.src in entrances and r.dst > lobby) > 0.77


def test_building_without_metadata():
    config = config_with((0, 1, 2))
    config = replace(config, building=replace(config.building, metadata=None))
    assert len(generate_requests(config, "evening", 10)) == 10


def test_no_trip_from_the_entrance():
    """The lobby is the top floor, so nobody can go up from it."""
    with pytest.raises(ValueError, match="above the entrance"):
        generate_requests(config_with((0, 1, 2), lobby_floor=2), "morning", 10)


def test_unknown_pattern():
    with pytest.raises(ValueError, match="pattern"):
        generate_requests(load_config(EXAMPLE), "night", 10)

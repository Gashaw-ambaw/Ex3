# Scenario tests of the event loop: the hand-computed examples, message order, bad answers and edge cases.
import csv
from dataclasses import replace
from pathlib import Path

import pytest
from test_messages import validate
from test_model import make_spec

from elevator_sim.__main__ import main
from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import BoardingTime
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import Simulation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"
SAMPLE = ROOT / "data" / "requests_sample.csv"
FLOORS = tuple(range(-5, 21))


def config_with(*initial_floors):
    """Equal elevators E1, E2.. with the values of contract 12 and std = 0."""
    base = replace(make_spec(FLOORS), boarding_time_s=BoardingTime(mean=1.2, std=0, min=0.3))
    specs = tuple(replace(base, id=f"E{i}", initial_floor=f) for i, f in enumerate(initial_floors, start=1))
    return SimulationConfig(seed=42, building=Building("B", FLOORS, specs))


def run(config, *requests, allocator=None):
    return Simulation(config, allocator or NearestAllocator()).run(list(requests)).rows


def times(rows):
    """(request_id, event) -> time."""
    return {(r["request_id"], r["event"]): r["time_s"] for r in rows}


def test_contract_example(tmp_path):
    """TC-15: the example rows of contract 12, exactly."""
    config = load_config(EXAMPLE)
    e1, e2 = config.elevators
    e1 = replace(e1, boarding_time_s=replace(e1.boarding_time_s, std=0))
    config = replace(config, building=replace(config.building, elevators=(e1, e2)))
    log = Simulation(config, NearestAllocator()).run([Request("R1", 3.1, 0, 7)])
    log.write_csv(tmp_path / "output.csv")
    assert (tmp_path / "output.csv").read_text(encoding="utf-8").splitlines()[1:] == [
        "R1,3.10,0,7,E1,ASSIGN,0",
        "R1,5.10,0,7,E1,PICKUP,0",
        "R1,22.22,0,7,E1,DROPOFF,7",
    ]


def test_sample_run(tmp_path):
    """TC-27: the sample file from the command line. Rows match the schema, three events per request."""
    out = tmp_path / "output.csv"
    main(["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--out", str(out)])
    with out.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        numbers = {"time_s": float(row["time_s"])} | {key: int(row[key]) for key in ("src", "dst", "floor")}
        validate(row | numbers, "OutputCsvRow")
    for request in load_requests(SAMPLE, load_config(EXAMPLE)):
        mine = [row for row in rows if row["request_id"] == request.request_id]
        assert [row["event"] for row in mine] == ["ASSIGN", "PICKUP", "DROPOFF"]
        assert [int(row["floor"]) for row in mine] == [request.src, request.src, request.dst]
        assert float(mine[0]["time_s"]) == request.time_s
    assert [float(row["time_s"]) for row in rows] == sorted(float(row["time_s"]) for row in rows)


@pytest.mark.parametrize(
    "start, r1, r2, expected",
    [
        pytest.param(5, (0, 9, 2), (1, 6, 12), (33.63, 50.75, 5.65, 21.52), id="a, t=1"),
        pytest.param(5, (0, 9, 2), (1.8, 6, 12), (33.63, 50.75, 5.65, 21.52), id="a, t=1.8"),
        pytest.param(5, (0, 9, 2), (1.9, 6, 12), (9.67, 26.78, 40.15, 56.02), id="a, t=1.9"),
        pytest.param(0, (0, 0, 5), (1, 5, 0), (2.00, 16.62, 16.62, 32.43), id="b, turn at 5"),
        pytest.param(5, (0, 9, 2), (6, 12, 15), (44.07, 61.18, 16.08, 28.20), id="c, halt at 9"),
    ],
)
def test_stop_order_example(start, r1, r2, expected):
    """TC-44. `expected` is PICKUP and DROPOFF of R1, then of R2."""
    result = times(run(config_with(start), Request("R1", *r1), Request("R2", *r2)))
    keys = [("R1", "PICKUP"), ("R1", "DROPOFF"), ("R2", "PICKUP"), ("R2", "DROPOFF")]
    assert [result[key] for key in keys] == pytest.approx(expected, abs=0.005)


class FakeAllocator:
    """Answers with a fixed value, or raises it if it is an error."""

    def __init__(self, answer):
        self.answer = answer

    def init(self, config):
        pass

    def allocate(self, request, states):
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.mark.parametrize(
    "answer, detail",
    [
        (Response("R1", "E2"), "rule 8: elevator E2 does not stop at floor 5"),
        (Response("R9", "E1"), "the Response has request_id 'R9'"),
        (None, "the allocator returned no Response"),
        (KeyError("boom"), "the allocator failed: KeyError"),
    ],
)
def test_invalid_response(answer, detail):
    """TC-12: the run stops, and the error names the request."""
    with pytest.raises(ValueError, match=f"request R1: {detail}"):
        run(load_config(EXAMPLE), Request("R1", 0.0, 5, 15), allocator=FakeAllocator(answer))


class SpyAllocator(NearestAllocator):
    """Nearest that records every call."""

    def __init__(self):
        self.calls = []

    def init(self, config):
        self.calls.append(("init", config))
        super().init(config)

    def allocate(self, request, states):
        self.calls.append((request, states))
        return super().allocate(request, states)


def test_message_order():
    """TC-28: init once, then each request at its time with one state per elevator, in configuration order."""
    config, spy = config_with(0, 10), SpyAllocator()
    requests = [Request("R3", 9.0, 3, 8), Request("R2", 1.0, 0, 5), Request("R10", 1.0, 0, 5)]
    run(config, *requests, allocator=spy)
    assert spy.calls[0] == ("init", config)
    assert [request.request_id for request, _ in spy.calls[1:]] == ["R10", "R2", "R3"]
    for request, states in spy.calls[1:]:
        assert [(s.elevator_id, s.time_s) for s in states] == [("E1", request.time_s), ("E2", request.time_s)]
    # The states are current: R2 sees the queue that R10 made.
    assert spy.calls[1][1][0].queue == ()
    assert spy.calls[2][1][0].queue == (0, 5)


def test_request_comes_before_an_elevator_event_at_the_same_time():
    """The doors are fully open at 2.0, and a passenger who calls at 2.0 still boards."""
    result = times(run(config_with(0), Request("R1", 0.0, 0, 5), Request("R2", 2.0, 0, 5)))
    assert result["R1", "PICKUP"] == result["R2", "PICKUP"] == 2.0


def test_elevators_with_the_same_time_go_in_configuration_order():
    rows = run(config_with(0, 10), Request("R1", 0.0, 10, 12), Request("R2", 0.0, 0, 2))
    assert [(r["event"], r["elevator_id"]) for r in rows[2:]] == [
        ("PICKUP", "E1"), ("PICKUP", "E2"), ("DROPOFF", "E1"), ("DROPOFF", "E2"),
    ]


@pytest.mark.parametrize(
    "requests",
    [
        pytest.param([], id="no requests"),
        pytest.param([("R1", 0.0, 0, 1)], id="one request"),
        pytest.param([("R1", 4.0, 0, 9), ("R2", 4.0, 9, 0)], id="same time"),
        pytest.param([("R1", 0.0, -5, -1), ("R2", 3.0, 2, -4)], id="negative floors"),
        pytest.param([("R1", 0.0, 0, 3), ("R2", 500.0, 3, 0)], id="idle between requests"),
    ],
)
def test_edge_cases(tmp_path, requests):
    """TC-30, with std = 0: the run ends, and every request has its three events in order."""
    rows = run(config_with(0), *(Request(*r) for r in requests))
    assert len(rows) == 3 * len(requests)
    result = times(rows)
    for request_id, time_s, *_ in requests:
        assert time_s == result[request_id, "ASSIGN"] <= result[request_id, "PICKUP"] < result[request_id, "DROPOFF"]


def test_same_simulation_can_run_twice():
    simulation = Simulation(config_with(0), NearestAllocator())
    requests = [Request("R1", 0.0, 0, 5)]
    assert simulation.run(requests).rows == simulation.run(requests).rows


def test_bad_input_writes_no_file(tmp_path):
    bad, out = tmp_path / "bad.csv", tmp_path / "output.csv"
    bad.write_text("request_id,time_s,src,dst\nR1,1.0,3,3\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="bad.csv: line 2: request R1: rule 6"):
        main(["--config", str(EXAMPLE), "--requests", str(bad), "--out", str(out)])
    assert not out.exists()

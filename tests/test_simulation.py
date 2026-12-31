# Scenario tests of the event loop: the hand-computed examples, message order, bad answers and edge cases.
import copy
import csv
import os
import random
import re
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest
from test_messages import validate
from test_model import make_spec

from elevator_sim.__main__ import ALLOCATORS, main
from elevator_sim.allocation.insertion import InsertionAllocator
from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.formats.output import original_id
from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import BoardingTime
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import Simulation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"
SAMPLE = ROOT / "data" / "requests_sample.csv"
FLOORS = tuple(range(-5, 21))


def config_with(*initial_floors, max_persons=13):
    """Equal elevators E1, E2.. with the values of contract 12 and std = 0."""
    base = replace(make_spec(FLOORS), max_persons=max_persons, boarding_time_s=BoardingTime(mean=1.2, std=0, min=0.3))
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
    config, spy, clock = config_with(0, 10), SpyAllocator(), []
    requests = [Request("R3", 9.0, 3, 8), Request("R2", 1.0, 0, 5), Request("R10", 1.0, 0, 5)]
    simulation, allocate = Simulation(config, spy), spy.allocate
    spy.allocate = lambda *message: (clock.append(simulation.time_s), allocate(*message))[1]
    simulation.run(requests)
    assert spy.calls[0] == ("init", config)
    assert [request.request_id for request, _ in spy.calls[1:]] == ["R10", "R2", "R3"]
    for request, states in spy.calls[1:]:
        assert [(s.elevator_id, s.time_s) for s in states] == [("E1", request.time_s), ("E2", request.time_s)]
    # The states are current: R2 sees the queue that R10 made.
    assert spy.calls[1][1][0].queue == ()
    assert spy.calls[2][1][0].queue == (0, 5)
    # No request is sent early: the virtual clock is at the call, and E1 has already left floor 0 when R3 calls.
    assert clock == [1.0, 1.0, 9.0]
    assert spy.calls[3][1][0].queue == (5,)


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


@pytest.mark.parametrize("used_as_output", ["config.json", "requests.csv", "."])
def test_bad_output_stops_before_the_run(tmp_path, monkeypatch, used_as_output):
    """TC-49: the output is an input file or a folder. The run does not start, and the inputs stay as they were."""
    config, requests = tmp_path / "config.json", tmp_path / "requests.csv"
    config.write_bytes(EXAMPLE.read_bytes())
    requests.write_bytes(SAMPLE.read_bytes())
    monkeypatch.setattr(Simulation, "start", lambda *args: pytest.fail("the run started"))
    with pytest.raises(SystemExit, match="error: "):
        main(["--config", str(config), "--requests", str(requests), "--out", str(tmp_path / used_as_output)])
    assert config.read_bytes() == EXAMPLE.read_bytes()
    assert requests.read_bytes() == SAMPLE.read_bytes()


def test_failed_run_keeps_the_old_output(tmp_path, monkeypatch):
    """TC-49: a run that stops in the middle does not change an old output and does not create a new one."""
    monkeypatch.setitem(ALLOCATORS, "nearest", lambda: FakeAllocator(None))
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text("old run", encoding="utf-8")
    for out in (old, new):
        with pytest.raises(SystemExit, match="no Response"):
            main(["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--out", str(out)])
    assert old.read_text(encoding="utf-8") == "old run"
    assert not new.exists()


def test_full_elevator_all_rows():
    """TC-29 a: the rows of std.md section 5."""
    rows = run(config_with(0, max_persons=1), Request("R1", 0.0, 0, 5), Request("R2", 0.0, 0, 5))
    assert [(r["request_id"], f"{r['time_s']:.2f}", r["event"], r["floor"]) for r in rows] == [
        ("R1", "0.00", "ASSIGN", 0),
        ("R2", "0.00", "ASSIGN", 0),
        ("R1", "2.00", "PICKUP", 0),
        ("R2-2", "2.00", "ASSIGN", 0),
        ("R1", "16.62", "DROPOFF", 5),
        ("R2-2", "31.23", "PICKUP", 0),
        ("R2-2", "45.85", "DROPOFF", 5),
    ]


def test_full_elevator_opens_for_a_planned_pickup():
    """TC-29 b: full on arrival at 5. The doors open, nobody leaves, and R2 has to call again."""
    result = times(run(config_with(0, max_persons=1), Request("R1", 0.0, 0, 9), Request("R2", 1.0, 5, 9)))
    assert result == {
        ("R1", "ASSIGN"): 0,
        ("R2", "ASSIGN"): 1,
        ("R1", "PICKUP"): 2,
        ("R2-2", "ASSIGN"): pytest.approx(16.62, abs=0.005),
        ("R1", "DROPOFF"): pytest.approx(28.78, abs=0.005),
        ("R2-2", "PICKUP"): pytest.approx(42.15, abs=0.005),
        ("R2-2", "DROPOFF"): pytest.approx(55.52, abs=0.005),
    }


@pytest.mark.parametrize(
    "start, places, r1, r2, expected",
    [
        pytest.param(0, 2, (0, 0, 5), (1, 0, 5), (2.00, 17.82, 2.00, 17.82), id="a, doors opening"),
        pytest.param(0, 2, (0, 0, 5), (2.5, 0, 5), (2.00, 22.32, 7.70, 22.32), id="b, boarding"),
        pytest.param(0, 2, (0, 0, 5), (4, 0, 5), (2.00, 22.32, 7.70, 22.32), id="c, closing"),
        pytest.param(5, 2, (0, 5, 9), (2.5, 5, 0), (2.00, 15.37, 28.73, 43.35), id="d, other direction"),
        pytest.param(0, 1, (0, 0, 5), (2.5, 0, 5), (2.00, 16.62, 31.23, 45.85), id="e, full"),
        pytest.param(0, 2, (0, 0, 5), (18, 5, 0), (2.00, 16.62, 22.32, 36.93), id="f, empty cabin"),
    ],
)
def test_late_call(start, places, r1, r2, expected):
    """TC-45: a call while the elevator is at the floor. Nobody sends a second request."""
    result = times(run(config_with(start, max_persons=places), Request("R1", *r1), Request("R2", *r2)))
    keys = [("R1", "PICKUP"), ("R1", "DROPOFF"), ("R2", "PICKUP"), ("R2", "DROPOFF")]
    assert len(result) == 6
    assert [result[key] for key in keys] == pytest.approx(expected, abs=0.005)


def retries(rows, input_ids):
    """Each id that is not in the input, with its original by the rule of original_id."""
    return {r["request_id"]: original_id(r["request_id"], input_ids) for r in rows if r["request_id"] not in input_ids}


def test_retry_id_skips_an_id_of_the_input():
    """R2 is left behind, and another passenger is already called R2-2 (later in the file)."""
    ids = {"R1", "R2", "R2-2"}
    requests = [Request("R1", 0.0, 0, 5), Request("R2", 0.0, 0, 5), Request("R2-2", 200.0, 3, 8)]
    rows = run(config_with(0, max_persons=1), *requests)
    assert retries(rows, ids) == {"R2-3": "R2"}
    assert [r["src"] for r in rows if r["request_id"] == "R2-2"] == [3, 3, 3]
    assert original_id("R2-2", ids) == "R2-2"


def test_input_passenger_with_a_suffix_is_left_behind():
    ids = {"R1", "R2-2"}
    rows = run(config_with(0, max_persons=1), Request("R1", 0.0, 0, 5), Request("R2-2", 0.0, 0, 5))
    assert retries(rows, ids) == {"R2-2-2": "R2-2"}


def test_left_behind_twice():
    """Three passengers and one place: R3 fails twice, and both retries come from R3 itself."""
    rows = run(config_with(0, max_persons=1), *(Request(f"R{n}", 0.0, 0, 5) for n in (1, 2, 3)))
    assert retries(rows, {"R1", "R2", "R3"}) == {"R2-2": "R2", "R3-2": "R3", "R3-3": "R3"}


def test_random_runs_with_full_elevators():
    """50 fixed seeds, 1 to 3 places: no elevator is over its limit, and each original arrives once."""
    seen_retries = 0
    for seed in range(50):
        rng = random.Random(seed)
        places = rng.randint(1, 3)
        # Ids that look like retries (R3-2, R3-2-2) are in the input on purpose.
        ids = [f"R{n}{suffix}" for n in range(8) for suffix in ("", "-2", "-2-2")]
        t, requests = 0.0, []
        for request_id in rng.sample(ids, len(ids)):
            t += rng.choice([0, 0, rng.uniform(0, 10)])
            src, dst = rng.sample(range(0, 8), 2)
            requests.append(Request(request_id, t, src, dst))
        rows = run(config_with(0, 7, max_persons=places), *requests)
        load = Counter()
        for row in rows:
            load[row["elevator_id"]] += {"ASSIGN": 0, "PICKUP": 1, "DROPOFF": -1}[row["event"]]
            assert 0 <= load[row["elevator_id"]] <= places, seed
        arrived = [original_id(r["request_id"], set(ids)) for r in rows if r["event"] == "DROPOFF"]
        assert sorted(arrived) == sorted(ids), seed
        assigned = [r["request_id"] for r in rows if r["event"] == "ASSIGN"]
        assert len(assigned) == len(set(assigned)), seed
        trips = {r.request_id: (r.src, r.dst) for r in requests}
        assert all((r["src"], r["dst"]) == trips[original_id(r["request_id"], set(ids))] for r in rows), seed
        seen_retries += len(assigned) - len(ids)
    assert seen_retries > 50  # the runs really have full elevators


def test_retries_are_sent_in_the_order_of_their_new_ids():
    """R2 becomes R2-3 and R2-2 becomes R2-2-2, so R2-2-2 is sent first (api.md section 2)."""
    rows = run(config_with(0, max_persons=1), *(Request(i, 0.0, 0, 5) for i in ("R1", "R2", "R2-2")))
    assigned = [r["request_id"] for r in rows if r["event"] == "ASSIGN"]
    assert assigned[3:5] == ["R2-2-2", "R2-3"]


class NearestWithoutPersons(NearestAllocator):
    """Nearest behind a simulator that does not send the optional `persons`."""

    def allocate(self, request, states):
        return super().allocate(request, [replace(state, persons=None) for state in states])


@pytest.mark.parametrize("allocator", [NearestAllocator, NearestWithoutPersons, InsertionAllocator])
def test_wrong_model_never_stops_the_run(allocator):
    """60 fixed seeds, random boarding times and 1 to 4 places: the model is often wrong, everyone still arrives."""
    for seed in range(60):
        rng = random.Random(seed)
        base = config_with(rng.randint(-5, 12), rng.randint(-5, 12), max_persons=rng.randint(1, 4))
        specs = tuple(replace(e, boarding_time_s=BoardingTime(mean=1.2, std=0.6, min=0.3)) for e in base.elevators)
        config = replace(base, seed=seed, building=replace(base.building, elevators=specs))
        requests, t = [], 0.0
        for n in range(30):
            t += rng.choice([0, rng.uniform(0, 6), rng.uniform(0, 25)])
            requests.append(Request(f"R{n}", t, *rng.sample(range(-5, 13), 2)))
        rows = run(config, *requests, allocator=allocator())
        delivered = [original_id(r["request_id"], {q.request_id for q in requests}) for r in rows if r["event"] == "DROPOFF"]
        assert sorted(delivered) == sorted(q.request_id for q in requests), seed


class ComparingAllocator(NearestAllocator):
    """Nearest that compares every model with the simulated elevator, right after the update."""

    def allocate(self, request, states):
        for state, elevator in zip(states, self.simulation.elevators):
            specs = {id(elevator.spec): elevator.spec}  # shared, not copied: much faster
            model = copy.deepcopy(self.models[state.elevator_id], dict(specs))
            model.update(request.time_s, state)
            real = copy.deepcopy(elevator, dict(specs))
            # Events at this very moment may be done in one and still wait in the other: do them in both.
            while model.next_event_s is not None and model.next_event_s <= request.time_s + 1e-6:
                model.step()
            while real.next_event_s is not None and real.next_event_s <= request.time_s + 1e-6:
                real.step(real.next_event_s)
            assert self.view(model) == self.view(real), (request, state)
            assert model.next_event_s == (real.next_event_s and pytest.approx(real.next_event_s, abs=1e-6))
        return super().allocate(request, states)

    @staticmethod
    def view(e):
        riders, waiting = ([p.request_id for p in group] for group in (e.riders, e.waiting))
        return riders, waiting, e.phase, e.direction, e.queue, e._floor


@pytest.mark.parametrize("mean", [1.0, 0.85])  # 0.85: a sum and a product of it differ by a float error
@pytest.mark.parametrize("door_close_s", [0, 2.5])
@pytest.mark.parametrize("door_open_s", [0, 2.0])
def test_model_follows_the_simulator(door_open_s, door_close_s, mean):
    """With std = 0 the allocator's model is never wrong. 40 fixed seeds, 1 to 3 places, many equal times."""
    for seed in range(40):
        rng = random.Random(seed)
        base = config_with(*(rng.randint(0, 7) for _ in range(rng.randint(1, 3))), max_persons=rng.randint(1, 3))
        values = {"door_open_s": door_open_s, "door_close_s": door_close_s, "boarding_time_s": BoardingTime(mean, 0, 0)}
        if seed % 2:  # whole seconds, for more equal times
            values |= {"max_speed_floors_per_s": 1.0, "acceleration_floors_per_s2": 1.0}
        specs = tuple(replace(e, **values) for e in base.elevators)
        config = replace(base, building=replace(base.building, elevators=specs))
        requests, t = [], 0.0
        for n in range(25):
            t += rng.choice([0, rng.randint(0, 5), rng.uniform(0, 10)])
            requests.append(Request(f"R{n}", t, *rng.sample(range(8), 2)))
        allocator = ComparingAllocator()
        allocator.simulation = Simulation(config, allocator)
        allocator.simulation.run(requests)


def test_allocate_time_printed(tmp_path, capsys):
    """TC-36: the summary and the `allocate` times are printed. The times themselves are not checked (NFR-02)."""
    main(["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--out", str(tmp_path / "output.csv")])
    printed = capsys.readouterr().out
    assert "288.11" in printed
    assert re.search(r"longest allocate time: \d+\.\d+ ms", printed)
    assert re.search(r"mean allocate time: \d+\.\d+ ms", printed)
    assert re.search(r"allocate calls above 0\.5 s: \d+ of 5\n", printed)


def test_longest_allocate_time(monkeypatch):
    """Two calls, of 0.25 s and 0.5 s on a fake clock: the longest one and the mean."""
    ticks = iter([10.0, 10.25, 20.0, 20.5])
    monkeypatch.setattr("elevator_sim.sim.engine.perf_counter", lambda: next(ticks))
    simulation = Simulation(config_with(0), NearestAllocator())
    simulation.run([Request("R1", 0, 0, 5), Request("R2", 1, 3, 4)])
    assert simulation.max_allocate_s == 0.5
    assert simulation.mean_allocate_s == 0.375


def test_slow_allocate_calls(monkeypatch):
    """Calls of 0.5 s and 0.75 s on a fake clock: only the second is above the limit. A new run starts from 0."""
    ticks = iter([10.0, 10.5, 20.0, 20.75])
    monkeypatch.setattr("elevator_sim.sim.engine.perf_counter", lambda: next(ticks))
    simulation = Simulation(config_with(0), NearestAllocator())
    simulation.run([Request("R1", 0, 0, 5), Request("R2", 1, 3, 4)])
    assert (simulation.slow_allocate_calls, simulation.allocate_calls) == (1, 2)
    simulation.start([])
    assert (simulation.slow_allocate_calls, simulation.allocate_calls) == (0, 0)


def test_mean_allocate_time_without_requests():
    simulation = Simulation(config_with(0), NearestAllocator())
    simulation.run([])
    assert simulation.mean_allocate_s == 0.0


def test_no_gui_import(tmp_path):
    """TC-38: without --gui, tkinter is not imported. A new process, because other tests do import it."""
    code = (
        "import sys; from elevator_sim.__main__ import main; main(sys.argv[1:]); "
        "sys.exit('tkinter was imported' if 'tkinter' in sys.modules else 0)"
    )
    args = ["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--out", str(tmp_path / "output.csv")]
    env = os.environ | {"PYTHONPATH": str(ROOT / "src")}
    done = subprocess.run([sys.executable, "-c", code, *args], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr

# Tests of the board files: the same data classes as the PC, the same algorithm files, and the server's answers.
import dataclasses
import importlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path

import pytest
from fake_board import FIRMWARE, BoardProcess, load_install

from elevator_sim.formats.config_loader import load_config
from elevator_sim.formats.messages import to_message

ROOT = Path(__file__).resolve().parents[1]
CONFIG = to_message(load_config(ROOT / "config/example.config.json"))
STATES = [{"elevator_id": e["id"], "time_s": 1.5, "floor": 0, "queue": [], "persons": 0} for e in CONFIG["building"]["elevators"]]
REQUEST = {"request_id": "R1", "time_s": 1.5, "src": 0, "dst": 5}


@pytest.fixture
def board_model(monkeypatch):
    """The package firmware/esp32/model, under another name than the PC's `model`."""
    folder = FIRMWARE / "model"
    spec = importlib.util.spec_from_file_location("board_model", folder / "__init__.py", submodule_search_locations=[str(folder)])
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "board_model", module)
    spec.loader.exec_module(module)
    yield module
    for name in [name for name in sys.modules if name.startswith("board_model.")]:
        del sys.modules[name]


@pytest.mark.parametrize("module, name", [
    ("building", "SimulationConfig"), ("building", "Building"), ("elevator", "BoardingTime"),
    ("elevator", "ElevatorSpec"), ("elevator", "ElevatorState"), ("request", "Request"), ("request", "Response"),
])
def test_board_model_has_the_same_fields(board_model, module, name):
    """Same names, order and defaults. MicroPython has no dataclasses, so the board has its own classes."""
    pc = getattr(importlib.import_module(f"elevator_sim.model.{module}"), name)
    board = getattr(importlib.import_module(f"board_model.{module}"), name)
    pc_fields = [(f.name, inspect.Parameter.empty if f.default is dataclasses.MISSING else f.default) for f in dataclasses.fields(pc)]
    assert [(p.name, p.default) for p in inspect.signature(board).parameters.values()] == pc_fields


def test_build(tmp_path):
    """The folder for the board: only these files, and the algorithm is a plain copy."""
    folder = tmp_path / "board"
    load_install().build(folder)
    allocation = ["__init__.py", "candidates.py", "elevator_model.py", "insertion.py"]
    expected = ["__future__.py", "main.py", "server.py", "wifi.py", "elevator_sim/__init__.py"]
    expected += [f"elevator_sim/allocation/{name}" for name in allocation]
    expected += [f"elevator_sim/model/{name}" for name in ("__init__.py", "building.py", "elevator.py", "request.py")]
    assert sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()) == sorted(expected)
    for name in allocation:
        source = ROOT / "src/elevator_sim/allocation" / name
        assert (folder / "elevator_sim/allocation" / name).read_bytes() == source.read_bytes()


@pytest.fixture
def ask(tmp_path):
    """Send one line to the server and return its next message."""
    board = BoardProcess(tmp_path / "board")

    def ask(line):
        board.send(line if isinstance(line, str) else json.dumps(line))
        while True:
            answer = board.receive(20)
            assert answer is not None, "the server does not answer"
            if answer.startswith("@EX3 "):
                return json.loads(answer.removeprefix("@EX3 "))

    yield ask
    board.stop()


def test_server_answers(ask):
    assert ask({"type": "ping", "token": "abc"}) == {"type": "pong", "token": "abc"}
    assert ask({"type": "init", "config": CONFIG}) == {"type": "ready"}
    answer = ask({"type": "allocate", "states": STATES, "request": REQUEST})
    assert answer.pop("compute_ms") >= 0
    assert answer.pop("type") == "response"
    assert answer.pop("response").keys() == {"request_id", "elevator_id"}
    assert answer == {}


@pytest.mark.parametrize("bad", [
    "not json", "[]", "{}", '{"type": "other"}', '{"type": "init", "config": {}}',
    {"type": "allocate", "states": STATES, "request": REQUEST},  # before init
])
def test_server_goes_on_after_an_error(ask, bad):
    answer = ask(bad)
    assert answer["type"] == "error" and answer["text"]
    assert ask({"type": "init", "config": CONFIG}) == {"type": "ready"}

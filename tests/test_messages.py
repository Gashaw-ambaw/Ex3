# Tests that model objects turn into messages that the contract schema accepts, and come back equal (TC-14).
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from elevator_sim.__main__ import ALLOCATORS
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.formats.messages import to_message
from elevator_sim.model.elevator import ElevatorState
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import Simulation

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "docs/contract/elevator-contract.schema.json").read_text(encoding="utf-8"))


def validate(message: dict, name: str) -> None:
    """Check a message against one definition of the contract schema."""
    Draft202012Validator({"$ref": f"#/$defs/{name}", "$defs": SCHEMA["$defs"]}).validate(message)


@pytest.mark.parametrize("queue", [(3, 7, 0), ()])
def test_elevator_state_message(queue):
    state = ElevatorState(elevator_id="E1", time_s=1.5, floor=0, queue=queue, persons=2)
    message = to_message(state)
    validate(message, "ElevatorState")
    assert message["queue"] == list(queue)
    assert "load_kg" not in message  # a None field is left out, the schema rejects null


def through_json(obj, folder: Path):
    """Send one object as the other side would get it: JSON text, checked by the schema, and an object again."""
    text = json.dumps(to_message(obj))
    data = json.loads(text)
    validate(data, type(obj).__name__)
    if type(obj).__name__ == "SimulationConfig":
        path = folder / "config.json"
        path.write_text(text, encoding="utf-8")
        return load_config(path)
    if "queue" in data:
        data["queue"] = tuple(data["queue"])
    return type(obj)(**data)


@pytest.mark.parametrize(
    "message",
    [
        pytest.param(load_config(ROOT / "config/example.config.json"), id="MSG-01"),
        pytest.param(ElevatorState("E1", 1.5, 0, (3, 7, 0), persons=2), id="MSG-02"),
        pytest.param(ElevatorState("E1", 1.5, -2), id="MSG-02, only the required fields"),
        pytest.param(Request("R1", 0.1 + 0.2, -5, 20), id="MSG-03"),
        pytest.param(Response("R1", "E2"), id="MSG-04"),
    ],
)
def test_json_round_trip(message, tmp_path):
    """TC-14: each message is valid and comes back equal."""
    assert through_json(message, tmp_path) == message


@pytest.mark.parametrize("name", ALLOCATORS)
def test_run_through_json(name, tmp_path):
    """TC-14: an allocator that gets and gives only JSON makes the same run. The Link will work like this."""

    class ThroughJson:
        def init(self, config):
            self.allocator = ALLOCATORS[name]()
            self.allocator.init(through_json(config, tmp_path))

        def allocate(self, request, states):
            states = [through_json(state, tmp_path) for state in states]
            return through_json(self.allocator.allocate(through_json(request, tmp_path), states), tmp_path)

    config = load_config(ROOT / "config/example.config.json")
    requests = load_requests(ROOT / "data/requests_sample.csv", config)
    rows = Simulation(config, ALLOCATORS[name]()).run(requests).rows
    assert Simulation(config, ThroughJson()).run(requests).rows == rows

# Tests that model objects turn into messages that the contract schema accepts.
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from elevator_sim.formats.messages import to_message
from elevator_sim.model.elevator import ElevatorState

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

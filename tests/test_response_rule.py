# Tests for the check the Simulator does on each Response (contract 13 rule 8 and api.md section 6).
from pathlib import Path

import pytest

from elevator_sim.formats.config_loader import load_config
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import check_response_floors

CONFIG = load_config(Path(__file__).resolve().parents[1] / "config" / "example.config.json")
REQUEST = Request("R1", 0.0, 5, 15)  # E1 serves both floors, E2 does not stop at 5


def test_valid_response():
    check_response_floors(CONFIG, REQUEST, Response("R1", "E1"))


@pytest.mark.parametrize(
    "response, detail",
    [
        (Response("R1", "E2"), "rule 8: elevator E2 does not stop at floor 5"),
        (Response("R1", "E9"), "rule 8: unknown elevator 'E9'"),
        (Response("R2", "E1"), "the Response has request_id 'R2'"),
    ],
)
def test_invalid_response(response, detail):
    with pytest.raises(ValueError, match=f"request R1: {detail}"):
        check_response_floors(CONFIG, REQUEST, response)


def test_missing_response():
    with pytest.raises(ValueError, match="request R1: the allocator returned no Response"):
        check_response_floors(CONFIG, REQUEST, None)

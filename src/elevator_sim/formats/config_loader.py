"""Load and validate the SimulationConfig (stubs)."""
from __future__ import annotations

from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "contract" / "elevator-contract.schema.json"


def load_config(path: str | Path) -> dict:
    """Read the config JSON, validate it with `jsonschema` and the section 13 checks."""
    raise NotImplementedError


def validate_schema(config: dict) -> None:
    """Validate against the contract JSON Schema (uses `jsonschema`)."""
    raise NotImplementedError


# Contract section 13: rules the schema does not check.
def check_unique_elevator_ids(config: dict) -> None:
    """1. Elevator ids are unique."""
    raise NotImplementedError


def check_elevator_floors_subset(config: dict) -> None:
    """2. Each elevator's floors are a subset of the building floors."""
    raise NotImplementedError


def check_initial_floor(config: dict) -> None:
    """3. `initial_floor` is one of the elevator's floors."""
    raise NotImplementedError


def check_range_min_max(config: dict) -> None:
    """4. In a floor range, max >= min."""
    raise NotImplementedError


def check_boarding_min_le_mean(config: dict) -> None:
    """5. In boarding time, min <= mean."""
    raise NotImplementedError


def check_request_floors(config: dict, requests: list) -> None:
    """6. For every request src != dst and some elevator stops at both."""
    raise NotImplementedError


def check_lobby_floor(config: dict) -> None:
    """7. `lobby_floor` is one of the building floors."""
    raise NotImplementedError


def check_response_floors(config: dict, request, response) -> None:
    """8. The elevator in a Response stops at both src and dst of the request."""
    raise NotImplementedError

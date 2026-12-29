"""Loader: reads the config JSON and requests.csv and checks them (schema, contract sections 11 and 13).

Every error is a ValueError that says the file, the key or line, and the broken rule.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match

from ..model.building import Building, BuildingMetadata, SimulationConfig
from ..model.elevator import BoardingTime, ElevatorSpec
from ..model.request import Request

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "contract" / "elevator-contract.schema.json"
REQUESTS_HEADER = ["request_id", "time_s", "src", "dst"]


def load_config(path: str | Path) -> SimulationConfig:
    """Read a config file, check it and return it as a SimulationConfig."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))  # -sig: a BOM is allowed
    except ValueError as error:  # broken JSON, or not UTF-8
        raise ValueError(f"{path}: invalid JSON: {error}") from None
    try:
        _check_finite(data)
        validate_schema(data)
        _whole_numbers_to_int(data)
        check_range_min_max(data)  # first, because the next checks expand the ranges
        check_unique_elevator_ids(data)
        check_elevator_floors_subset(data)
        check_initial_floor(data)
        check_boarding_min_le_mean(data)
        check_lobby_floor(data)
    except ValueError as error:
        raise ValueError(f"{path}: {error}") from None
    return _build(data)


def load_requests(path: str | Path, config: SimulationConfig) -> list[Request]:
    """Read a requests.csv file, check every row and return the requests in order (contract 11)."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:  # -sig: a BOM is allowed
            rows = list(csv.reader(file))
    except UnicodeDecodeError as error:
        raise ValueError(f"{path}: not a UTF-8 file: {error}") from None
    except csv.Error as error:  # for example a quote that is never closed
        raise ValueError(f"{path}: not a valid CSV file: {error}") from None
    while rows and len(rows[-1]) <= 1 and not "".join(rows[-1]).strip():
        rows.pop()  # blank lines at the end of the file
    if not rows or rows[0] != REQUESTS_HEADER:
        raise ValueError(f"{path}: line 1: the header must be {','.join(REQUESTS_HEADER)}")

    requests: list[Request] = []
    seen = set()
    for line, row in enumerate(rows[1:], start=2):
        try:
            request = _parse_request(row)
            if request.request_id in seen:
                raise ValueError(f"request_id {request.request_id!r} is used twice")
            if requests and request.time_s < requests[-1].time_s:
                raise ValueError(f"time_s {request.time_s} is before the previous row ({requests[-1].time_s})")
            check_request_floors(config, request)
        except ValueError as error:
            raise ValueError(f"{path}: line {line}: {error}") from None
        seen.add(request.request_id)
        requests.append(request)
    # Rows with equal times are accepted in any order and sorted by id as text (Q-6).
    return sorted(requests, key=lambda r: (r.time_s, r.request_id))


def _parse_request(row: list[str]) -> Request:
    """Turn one CSV row into a Request. The error names the field."""
    if len(row) != len(REQUESTS_HEADER):
        raise ValueError(f"expected {len(REQUESTS_HEADER)} fields, found {len(row)}")
    for name, text in zip(REQUESTS_HEADER, row):
        if not text.strip():
            raise ValueError(f"{name} is empty")
    request_id, time_text, src, dst = row
    try:
        time_s = float(time_text)
    except ValueError:
        raise ValueError(f"time_s {time_text!r} is not a number") from None
    if not math.isfinite(time_s) or time_s < 0:
        raise ValueError(f"time_s {time_text!r} must be finite and at least 0")
    return Request(request_id, time_s, _parse_floor("src", src), _parse_floor("dst", dst))


def _parse_floor(name: str, text: str) -> int:
    """Read a floor: a whole number, may be negative."""
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"{name} {text!r} is not a whole number") from None


def validate_schema(config: dict) -> None:
    """Check the config against the contract JSON Schema and report the most relevant error."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    error = best_match(Draft202012Validator(schema).iter_errors(config))
    if error:
        raise ValueError(f"{_key(error.absolute_path)}: schema: {error.message}")


def _key(parts) -> str:
    """Turn a path like ("building", "elevators", 0) into "building.elevators[0]"."""
    text = "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in parts)
    return text.lstrip(".") or "(root)"


def _check_finite(value, parts: tuple = ()) -> None:
    """Reject NaN and Infinity anywhere in the file. Python reads them, and the schema allows them."""
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{_key(parts)}: {value} is not a finite number")
    if isinstance(value, dict):
        for key, item in value.items():
            _check_finite(item, (*parts, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _check_finite(item, (*parts, index))


def _whole_numbers_to_int(config: dict) -> None:
    """Change values like 5.0 to 5. The schema accepts them as integers, but range() does not."""
    config["seed"] = int(config["seed"])
    building = config["building"]
    building["floors"] = _int_floors(building["floors"])
    metadata = building.get("metadata", {})
    for key in ("lobby_floor", "occupants"):
        if key in metadata:
            metadata[key] = int(metadata[key])
    for elevator in building["elevators"]:
        elevator["floors"] = _int_floors(elevator["floors"])
        elevator["initial_floor"] = int(elevator["initial_floor"])
        elevator["max_persons"] = int(elevator["max_persons"])


def _int_floors(floors: dict | list) -> dict | list:
    """Apply int() to a contract `Floors` value (a range or a list)."""
    if isinstance(floors, dict):
        return {"min": int(floors["min"]), "max": int(floors["max"])}
    return [int(floor) for floor in floors]


def _expand(floors: dict | list) -> tuple[int, ...]:
    """Turn a contract `Floors` value into a sorted tuple of floors."""
    if isinstance(floors, dict):
        return tuple(range(floors["min"], floors["max"] + 1))
    return tuple(sorted(floors))


def _build(data: dict) -> SimulationConfig:
    """Make the model objects from data that already passed all checks."""
    building = data["building"]
    elevators = tuple(
        ElevatorSpec(
            **{
                **elevator,
                "floors": _expand(elevator["floors"]),
                "boarding_time_s": BoardingTime(**elevator["boarding_time_s"]),
            }
        )
        for elevator in building["elevators"]
    )
    metadata = BuildingMetadata(**building["metadata"]) if "metadata" in building else None
    return SimulationConfig(
        seed=data["seed"],
        building=Building(
            name=building["name"],
            floors=_expand(building["floors"]),
            elevators=elevators,
            address=building.get("address"),
            metadata=metadata,
        ),
    )


# Contract section 13: rules the schema does not check.
def check_unique_elevator_ids(config: dict) -> None:
    """Rule 1: elevator ids are unique."""
    seen = set()
    for index, elevator in enumerate(config["building"]["elevators"]):
        if elevator["id"] in seen:
            raise ValueError(f"building.elevators[{index}].id: rule 1: id {elevator['id']!r} is used twice")
        seen.add(elevator["id"])


def check_elevator_floors_subset(config: dict) -> None:
    """Rule 2: each elevator's floors are floors of the building."""
    building = set(_expand(config["building"]["floors"]))
    for index, elevator in enumerate(config["building"]["elevators"]):
        extra = sorted(set(_expand(elevator["floors"])) - building)
        if extra:
            raise ValueError(f"building.elevators[{index}].floors: rule 2: floors {extra} are not in the building")


def check_initial_floor(config: dict) -> None:
    """Rule 3: `initial_floor` is one of the elevator's floors."""
    for index, elevator in enumerate(config["building"]["elevators"]):
        if elevator["initial_floor"] not in _expand(elevator["floors"]):
            raise ValueError(
                f"building.elevators[{index}].initial_floor: rule 3: "
                f"floor {elevator['initial_floor']} is not one of the elevator's floors"
            )


def check_range_min_max(config: dict) -> None:
    """Rule 4: in a floor range, max >= min (building and elevators)."""
    building = config["building"]
    places = [("building.floors", building["floors"])]
    places += [(f"building.elevators[{i}].floors", e["floors"]) for i, e in enumerate(building["elevators"])]
    for key, floors in places:
        if isinstance(floors, dict) and floors["max"] < floors["min"]:
            raise ValueError(f"{key}: rule 4: max {floors['max']} is below min {floors['min']}")


def check_boarding_min_le_mean(config: dict) -> None:
    """Rule 5: in boarding time, min <= mean."""
    for index, elevator in enumerate(config["building"]["elevators"]):
        boarding = elevator["boarding_time_s"]
        if boarding["min"] > boarding["mean"]:
            raise ValueError(
                f"building.elevators[{index}].boarding_time_s: rule 5: "
                f"min {boarding['min']} is above mean {boarding['mean']}"
            )


def check_request_floors(config: SimulationConfig, request: Request) -> None:
    """Rule 6: src != dst and some elevator stops at both. Used on each row of requests.csv."""
    where = f"request {request.request_id}: rule 6"
    if request.src == request.dst:
        raise ValueError(f"{where}: src and dst are the same floor ({request.src})")
    if not any(e.stops_at(request.src) and e.stops_at(request.dst) for e in config.elevators):
        raise ValueError(f"{where}: no elevator stops at both {request.src} and {request.dst}")


def check_lobby_floor(config: dict) -> None:
    """Rule 7: `lobby_floor` is one of the building floors."""
    lobby = config["building"].get("metadata", {}).get("lobby_floor")
    if lobby is not None and lobby not in _expand(config["building"]["floors"]):
        raise ValueError(f"building.metadata.lobby_floor: rule 7: floor {lobby} is not in the building")

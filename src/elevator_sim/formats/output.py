"""Write output.csv (stub)."""
from __future__ import annotations

from pathlib import Path

OUTPUT_HEADER = ["request_id", "time_s", "src", "dst", "elevator_id", "event", "floor"]


def write_output(rows: list[dict], path: str | Path) -> None:
    """Write output rows (ASSIGN / PICKUP / DROPOFF) with OUTPUT_HEADER."""
    raise NotImplementedError

"""EventLog: collects the ASSIGN, PICKUP and DROPOFF rows and writes output.csv (contract 12)."""
from __future__ import annotations

import csv
from pathlib import Path

OUTPUT_HEADER = ["request_id", "time_s", "src", "dst", "elevator_id", "event", "floor"]
EVENTS = ("ASSIGN", "PICKUP", "DROPOFF")


class EventLog:
    """The rows of one run, in the order they happened."""

    def __init__(self) -> None:
        """Start with no rows."""
        self.rows: list[dict] = []

    def add(self, event: str, request, elevator_id: str, floor: int, t: float) -> None:
        """Add one row. `request` is a Request or a Passenger: it needs request_id, src and dst."""
        if event not in EVENTS:
            raise ValueError(f"unknown event {event!r}")
        values = (request.request_id, t, request.src, request.dst, elevator_id, event, floor)
        self.rows.append(dict(zip(OUTPUT_HEADER, values)))

    def write_csv(self, path: str | Path) -> None:
        """Write the file, with times rounded to 2 decimals. Every system gets the same bytes."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, OUTPUT_HEADER, lineterminator="\n")
            writer.writeheader()
            for row in self.rows:
                writer.writerow(row | {"time_s": f"{row['time_s']:.2f}"})

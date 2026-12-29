"""EventLog: collects the ASSIGN, PICKUP and DROPOFF rows and writes output.csv (contract 12).

Also `original_id`: which input request a retry belongs to, and `check_output`: can the output file be written.
"""
from __future__ import annotations

import csv
from pathlib import Path

OUTPUT_HEADER = ["request_id", "time_s", "src", "dst", "elevator_id", "event", "floor"]
EVENTS = ("ASSIGN", "PICKUP", "DROPOFF")


def original_id(request_id: str, input_ids) -> str:
    """The passenger behind an output row. `input_ids` are the ids of requests.csv (Q-1).

    An id of the input is itself. Any other id is a retry: its original is the id without the last "-n".
    """
    return request_id if request_id in input_ids else request_id.rpartition("-")[0]


def check_output(path: str | Path, *inputs: str | Path) -> None:
    """Stop before a run if `path` is one of the input files or cannot be written. No file is changed.

    `samefile` compares the files and not the names, so another spelling of the path or a link is found too.
    """
    path = Path(path)
    if path.exists():
        for name in inputs:
            if path.samefile(name):
                raise ValueError(f"{path}: the output is also an input file ({name})")
        path.open("r+b").close()  # opens for writing, and keeps the content
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.open("xb").close()
        path.unlink()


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

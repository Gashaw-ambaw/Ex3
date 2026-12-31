"""Metrics (FR-13): computes the summary of a run from output.csv and requests.csv.

`summarize` returns plain data, `format_summary` makes the text. Example: python -m elevator_sim.metrics --help
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .formats.config_loader import REQUESTS_HEADER
from .formats.output import OUTPUT_HEADER, original_id


def summarize(output: str | Path, requests: str | Path) -> dict:
    """Return the values of one run as a dict. Times are in seconds, and None if there are no passengers.

    A repeated request counts with its first one (Q-1): from the first ASSIGN to the DROPOFF. A passenger
    without a DROPOFF is an error, because the sum would look better than it is.
    """
    events, served, assigned = _passengers(output, requests)
    waits = [times["PICKUP"] - times["ASSIGN"] for times in events.values()]
    rides = [times["DROPOFF"] - times["PICKUP"] for times in events.values()]
    totals = list(_totals(events).values())
    return {
        "passengers": len(events),
        "sum_total_s": sum(totals),  # the objective (D3)
        "mean_total_s": _mean(totals),
        "max_total_s": max(totals, default=None),
        "mean_wait_s": _mean(waits),
        "max_wait_s": max(waits, default=None),
        "mean_ride_s": _mean(rides),
        "retries": assigned - len(events),
        "served": dict(sorted(served.items())),
    }


def total_times(output: str | Path, requests: str | Path) -> dict[str, float]:
    """The total time of each passenger, by the id in requests.csv. Repeated requests as in `summarize`."""
    return _totals(_passengers(output, requests)[0])


def _totals(events: dict) -> dict[str, float]:
    return {passenger: times["DROPOFF"] - times["ASSIGN"] for passenger, times in events.items()}


def _passengers(output: str | Path, requests: str | Path) -> tuple[dict, dict, int]:
    """Return passenger -> event -> time, elevator -> passengers it delivered, and the number of ASSIGN rows."""
    input_ids = [row["request_id"] for _, row in _read(requests, REQUESTS_HEADER)]
    events = {request_id: {} for request_id in input_ids}  # passenger -> event -> time
    served = {}  # elevator -> passengers it delivered
    assigned = 0
    for line, row in _read(output, OUTPUT_HEADER):
        passenger, event, elevator = original_id(row["request_id"], events), row["event"], row["elevator_id"]
        if passenger not in events:
            raise ValueError(f"{output}: line {line}: request {row['request_id']!r} is not in {requests}")
        try:
            time_s = float(row["time_s"])
        except ValueError:
            raise ValueError(f"{output}: line {line}: time_s {row['time_s']!r} is not a number") from None
        served.setdefault(elevator, 0)
        if event == "ASSIGN":
            assigned += 1
            events[passenger].setdefault(event, time_s)  # keep the first one
        else:
            events[passenger][event] = time_s
        if event == "DROPOFF":
            served[elevator] += 1

    for passenger, times in events.items():
        for event in ("ASSIGN", "PICKUP", "DROPOFF"):
            if event not in times:
                raise ValueError(f"{output}: passenger {passenger} has no {event}")
    return events, served, assigned


def format_summary(summary: dict) -> str:
    """The summary as text, one value in a line."""

    def seconds(key: str) -> str:
        return "-" if summary[key] is None else f"{summary[key]:.2f} s"

    served = ", ".join(f"{elevator} {count}" for elevator, count in summary["served"].items())
    lines = [
        ("passengers", summary["passengers"]),
        ("sum of total times", seconds("sum_total_s")),
        ("mean total time", seconds("mean_total_s")),
        ("maximum total time", seconds("max_total_s")),
        ("mean wait", seconds("mean_wait_s")),
        ("maximum wait", seconds("max_wait_s")),
        ("mean ride", seconds("mean_ride_s")),
        ("retries", summary["retries"]),
        ("passengers served", served or "-"),
    ]
    return "\n".join(f"{name}: {value}" for name, value in lines)


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def _read(path: str | Path, header: list[str]):
    """Yield (line number, row as a dict) of a CSV file, after a check of the header and the number of fields.

    Lines with only spaces are skipped at the end of the file. Between the rows they are an error.
    """
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as file:  # -sig: a BOM is allowed
            reader = csv.reader(file)
            if next(reader, None) != header:
                raise ValueError(f"{path}: line 1: the header must be {','.join(header)}")
            blank = None  # line number of the first line of spaces, if no row came after it yet
            for fields in reader:
                if not fields:
                    continue  # an empty line
                if len(fields) == 1 and not fields[0].strip():
                    blank = blank or reader.line_num
                    continue
                if blank:
                    raise ValueError(f"{path}: line {blank}: expected {len(header)} fields, found 1")
                if len(fields) != len(header):
                    found = f"expected {len(header)} fields, found {len(fields)}"
                    raise ValueError(f"{path}: line {reader.line_num}: {found}")
                yield reader.line_num, dict(zip(header, fields))
    except csv.Error as error:  # for example a quote that is never closed
        raise ValueError(f"{path}: not a valid CSV file: {error}") from None


def main(argv: list[str] | None = None) -> None:
    """Command line: print the summary of a run that is already on the disk."""
    parser = argparse.ArgumentParser(prog="elevator_sim.metrics", description="Summarize one run.")
    parser.add_argument("--output", type=Path, required=True, help="output.csv of the run")
    parser.add_argument("--requests", type=Path, required=True, help="requests.csv of the run")
    args = parser.parse_args(argv)
    try:
        print(format_summary(summarize(args.output, args.requests)))
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None


if __name__ == "__main__":
    main()

"""Request generator (FR-03): writes a random requests.csv from a config, a pattern, a count and the config seed.

Example: python -m elevator_sim.formats.generator --config c.json --pattern morning --count 100
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from ..model.building import SimulationConfig
from ..model.request import Request
from .config_loader import REQUESTS_HEADER, load_config
from .output import check_output

# The numbers are our choice (EDD section 2).
PATTERNS = {  # the parts of each pattern, one window after the other: the share of the trips that go up
    "morning": (1.0,),
    "lunch": (0.5,),
    "evening": (0.0,),
    "day": (1.0, 0.5, 0.0),
}
WINDOW_S = 1800  # seconds of one part, with the peak in the middle
PATTERN_SHARE = 0.8  # the other trips are between random floors
LOBBY_SHARE = 0.8  # of the entrance trips; the floors below the lobby share the rest


def generate_requests(config: SimulationConfig, pattern: str, count: int) -> list[Request]:
    """Draw `count` requests from the config `seed`, sorted by time_s and then by request_id as text."""
    if pattern not in PATTERNS:
        raise ValueError(f"unknown pattern {pattern!r}, expected one of {', '.join(PATTERNS)}")
    if count < 1:
        raise ValueError(f"count {count} must be at least 1")
    trips = _possible_trips(config)
    lobby = _lobby_floor(config)
    from_lobby = [(src, dst) for src, dst in trips if src == lobby < dst]
    from_below = [(src, dst) for src, dst in trips if src < lobby < dst]
    if not from_lobby and not from_below:
        raise ValueError(f"no elevator goes from the entrance (floor {lobby} or below) to a floor above the entrance")

    rng = random.Random(f"requests:{config.seed}:{pattern}")
    parts = PATTERNS[pattern]
    calls = []
    for number, up_share in enumerate(parts):
        part_count = count // len(parts) + (number < count % len(parts))  # the first parts get what is left
        start = number * WINDOW_S
        for _ in range(part_count):
            time_s = round(rng.triangular(start, start + WINDOW_S), 2)
            if rng.random() >= PATTERN_SHARE:
                src, dst = rng.choice(trips)
            else:
                use_lobby = from_lobby and (not from_below or rng.random() < LOBBY_SHARE)
                src, dst = rng.choice(from_lobby if use_lobby else from_below)
                if rng.random() >= up_share:
                    src, dst = dst, src
            calls.append((time_s, src, dst))
    calls.sort(key=lambda call: call[0])
    return _in_file_order(Request(f"R{n}", *call) for n, call in enumerate(calls, start=1))


def write_requests(path: str | Path, requests: list[Request]) -> None:
    """Write requests.csv (contract 11). Every system gets the same bytes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(REQUESTS_HEADER)
        for r in _in_file_order(requests):
            writer.writerow([r.request_id, f"{r.time_s:.2f}", r.src, r.dst])


def _in_file_order(requests) -> list[Request]:
    """Contract 11: by time, then by request_id. As text, R10 is before R2 (Q-6)."""
    return sorted(requests, key=lambda r: (r.time_s, r.request_id))


def _possible_trips(config: SimulationConfig) -> list[tuple[int, int]]:
    """All (src, dst) that one elevator can serve, in a fixed order."""
    return sorted({(a, b) for e in config.elevators for a in e.floors for b in e.floors if a != b})


def _lobby_floor(config: SimulationConfig) -> int:
    """`lobby_floor` is optional: without it, floor 0, or the lowest floor if there is no floor 0."""
    metadata = config.building.metadata
    if metadata is not None and metadata.lobby_floor is not None:
        return metadata.lobby_floor
    return 0 if 0 in config.floor_set() else min(config.building.floors)


def main(argv: list[str] | None = None) -> None:
    """Command line. Bad input stops the program and no file is written (UC-04)."""
    parser = argparse.ArgumentParser(prog="elevator_sim.formats.generator", description="Generate requests.csv.")
    parser.add_argument("--config", type=Path, required=True, help="configuration file (JSON); its seed is used")
    parser.add_argument("--pattern", choices=PATTERNS, required=True)
    parser.add_argument("--count", type=int, required=True, help="number of requests")
    parser.add_argument("--out", type=Path, default=Path("out/requests.csv"), help="default: out/requests.csv")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        check_output(args.out, args.config)
        requests = generate_requests(config, args.pattern, args.count)
        write_requests(args.out, requests)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(f"{len(requests)} requests written to {args.out}")


if __name__ == "__main__":
    main()

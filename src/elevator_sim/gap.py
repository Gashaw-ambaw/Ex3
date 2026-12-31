"""Gap to the optimum on very small cases: try every plan (one elevator for each passenger), knowing all the calls.

The best plan is the best only among fixed plans with the stop order of our Simulator (D7).
Example: python -m elevator_sim.gap --configs config/low.config.json --seeds 100 101 --size 12
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from itertools import product
from pathlib import Path

from .__main__ import ALLOCATORS
from .compare import check_no_repeats, format_table, write_table
from .formats.config_loader import load_config
from .formats.generator import PATTERNS, generate_requests
from .formats.output import check_output, original_id
from .model.building import SimulationConfig
from .model.request import Request, Response
from .sim.engine import Simulation

COUNT = 100  # requests generated for a case; only the middle ones are used


class FixedPlan:
    """An allocator that only reads its plan. A passenger who calls again gets the same elevator."""

    def __init__(self, plan: dict[str, str]) -> None:
        self.plan = plan

    def init(self, config: SimulationConfig) -> None:
        """Nothing to prepare."""

    def allocate(self, request: Request, states) -> Response:
        """The elevator of the plan."""
        return Response(request.request_id, self.plan[original_id(request.request_id, self.plan)])


def run_sum(config: SimulationConfig, allocator, requests: list[Request]) -> float:
    """The sum of total times of one run (D3)."""
    rows = Simulation(config, allocator).run(requests).rows
    arrivals = [row["time_s"] for row in rows if row["event"] == "DROPOFF"]
    if len(arrivals) != len(requests):
        raise ValueError(f"{len(arrivals)} of {len(requests)} passengers arrived")
    return sum(arrivals) - sum(request.time_s for request in requests)


def best_plan(config: SimulationConfig, requests: list[Request]) -> tuple[float, dict[str, str], int]:
    """Try all plans. Return the smallest sum, its plan (the first on a tie) and the number of plans."""
    ids = [request.request_id for request in requests]
    choices = [[e.id for e in config.elevators if e.stops_at(r.src) and e.stops_at(r.dst)] for r in requests]
    best, best_choice, plans = float("inf"), None, 0
    for choice in product(*choices):
        plans += 1
        total = run_sum(config, FixedPlan(dict(zip(ids, choice))), requests)
        if total < best:
            best, best_choice = total, choice
    return best, dict(zip(ids, best_choice)), plans


def middle(requests: list, size: int) -> list:
    """The `size` requests in the middle of the list, where the traffic is dense."""
    if not 1 <= size <= len(requests):
        raise ValueError(f"size {size} must be from 1 to {len(requests)}")
    start = (len(requests) - size) // 2
    return requests[start:start + size]


def case(path: Path, pattern: str, seed: int, size: int) -> dict:
    """One table row: the best plan, and the sum and the gap of every allocator."""
    config = replace(load_config(path), seed=seed)
    requests = middle(generate_requests(config, pattern, COUNT), size)
    best, _, plans = best_plan(config, requests)
    row = {"config": path.name.removesuffix(".config.json"), "pattern": pattern, "seed": seed, "plans": plans,
           "best_sum_s": f"{best:.2f}"}
    for name, allocator in ALLOCATORS.items():
        total = run_sum(config, allocator(), requests)
        row |= {f"{name}_sum_s": f"{total:.2f}", f"{name}_gap_percent": f"{100 * (total / best - 1) + 0.0:.2f}"}
    return row


def summary_rows(rows: list[dict]) -> list[dict]:
    """The gaps of each allocator, for each building and for all the cases."""
    result = []
    for config in [*dict.fromkeys(row["config"] for row in rows), "all"]:
        for name in ALLOCATORS:
            gaps = [float(row[f"{name}_gap_percent"]) for row in rows if config in (row["config"], "all")]
            result.append({"config": config, "allocator": name, "cases": len(gaps),
                           "mean_gap_percent": f"{sum(gaps) / len(gaps):.2f}",
                           "max_gap_percent": f"{max(gaps):.2f}",
                           "at_best": sum(abs(gap) < 0.01 for gap in gaps),
                           "below_best": sum(gap <= -0.01 for gap in gaps)})
    return result


def main(argv: list[str] | None = None) -> None:
    """Command line. The table is written only after all cases succeeded."""
    parser = argparse.ArgumentParser(prog="elevator_sim.gap", description="Gap to the best plan on very small cases.")
    parser.add_argument("--configs", type=Path, nargs="+", required=True, help="configuration files; their seed is not used")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--patterns", choices=PATTERNS, nargs="+", default=["morning", "lunch", "evening"])
    parser.add_argument("--size", type=int, default=12, help="passengers in each case, default: 12")
    parser.add_argument("--out", type=Path, default=Path("out/gap.csv"), help="default: out/gap.csv")
    args = parser.parse_args(argv)
    try:
        check_no_repeats("--configs", args.configs)
        check_no_repeats("--seeds", args.seeds)
        check_no_repeats("--patterns", args.patterns)
        check_output(args.out, *args.configs)
        rows = [case(c, p, s, args.size) for c in args.configs for p in args.patterns for s in args.seeds]
        write_table(args.out, rows)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(format_table(rows), format_table(summary_rows(rows)), sep="\n\n")
    print(f"{len(rows)} cases written to {args.out}")


if __name__ == "__main__":
    main()

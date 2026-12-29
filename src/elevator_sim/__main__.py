"""Command line: run one simulation, write output.csv and print the summary. Example: python -m elevator_sim --help"""
from __future__ import annotations

import argparse
from pathlib import Path

from .allocation.insertion import InsertionAllocator
from .allocation.nearest import NearestAllocator
from .formats.config_loader import load_config, load_requests
from .metrics import format_summary, summarize
from .sim.engine import Simulation

ALLOCATORS = {"nearest": NearestAllocator, "insertion": InsertionAllocator}


def main(argv: list[str] | None = None) -> None:
    """Read the inputs, run, and write the output. Bad input stops the program before the run."""
    parser = argparse.ArgumentParser(prog="elevator_sim", description="Run one elevator simulation.")
    parser.add_argument("--config", type=Path, required=True, help="configuration file (JSON)")
    parser.add_argument("--requests", type=Path, required=True, help="requests file (CSV)")
    parser.add_argument("--allocator", choices=ALLOCATORS, default="nearest")
    parser.add_argument("--out", type=Path, default=Path("out/output.csv"), help="default: out/output.csv")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        requests = load_requests(args.requests, config)
        simulation = Simulation(config, ALLOCATORS[args.allocator]())
        log = simulation.run(requests)
        log.write_csv(args.out)
        summary = summarize(args.out, args.requests)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(f"{len(requests)} requests, {len(log.rows)} rows written to {args.out}")
    print(format_summary(summary))
    print(f"longest allocate time: {simulation.max_allocate_s * 1000:.3f} ms")


if __name__ == "__main__":
    main()

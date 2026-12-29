"""Command line: run one simulation and write output.csv. Example: python -m elevator_sim --help"""
from __future__ import annotations

import argparse
from pathlib import Path

from .allocation.nearest import NearestAllocator
from .formats.config_loader import load_config, load_requests
from .sim.engine import Simulation

ALLOCATORS = {"nearest": NearestAllocator}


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
        log = Simulation(config, ALLOCATORS[args.allocator]()).run(requests)
        log.write_csv(args.out)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(f"{len(requests)} requests, {len(log.rows)} rows written to {args.out}")


if __name__ == "__main__":
    main()

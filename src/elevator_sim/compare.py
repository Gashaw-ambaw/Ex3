"""Compare allocators: run every seed, pattern and allocator, and write one table (table.csv).

Example: python -m elevator_sim.compare --config c.json --seeds 1 2 3 --patterns morning day --count 100
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import replace
from pathlib import Path

from .__main__ import ALLOCATORS
from .formats.config_loader import load_config, load_requests
from .formats.generator import PATTERNS, generate_requests, write_requests
from .formats.output import check_output
from .metrics import summarize
from .model.building import SimulationConfig
from .sim.engine import Simulation


def compare(config: SimulationConfig, seeds, patterns, allocators, count: int, folder: Path) -> list[dict]:
    """One row for each run. All allocators get the same requests file. The files of each run stay in `folder`."""
    rows = []
    for pattern in patterns:
        for seed in seeds:
            seeded = replace(config, seed=seed)
            path = folder / f"{pattern}_{count}_seed{seed}.csv"
            write_requests(path, generate_requests(seeded, pattern, count))
            requests = load_requests(path, seeded)
            for allocator in allocators:
                output = folder / f"{path.stem}_{allocator}.csv"
                Simulation(seeded, ALLOCATORS[allocator]()).run(requests).write_csv(output)
                summary = summarize(output, path)
                values = {k: f"{v:.2f}" if isinstance(v, float) else v for k, v in summary.items()}
                values["served"] = ", ".join(f"{elevator} {n}" for elevator, n in summary["served"].items())
                rows.append({"pattern": pattern, "seed": seed, "allocator": allocator} | values)
    return rows


def format_table(rows: list[dict]) -> str:
    """The rows as text, in columns."""
    lines = [list(rows[0])] + [[str(value) for value in row.values()] for row in rows]
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(text.ljust(width) for text, width in zip(line, widths)).rstrip() for line in lines)


def main(argv: list[str] | None = None) -> None:
    """Command line. The table is written only after all runs succeeded."""
    parser = argparse.ArgumentParser(prog="elevator_sim.compare", description="Compare allocators in one table.")
    parser.add_argument("--config", type=Path, required=True, help="configuration file (JSON); its seed is not used")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--patterns", choices=PATTERNS, nargs="+", default=list(PATTERNS), help="default: all")
    parser.add_argument("--allocators", choices=ALLOCATORS, nargs="+", default=list(ALLOCATORS), help="default: all")
    parser.add_argument("--count", type=int, default=100, help="requests in each run, default: 100")
    parser.add_argument("--out", type=Path, default=Path("out/compare"), help="folder, default: out/compare")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        table = args.out / "table.csv"
        check_output(table, args.config)
        rows = compare(config, args.seeds, args.patterns, args.allocators, args.count, args.out)
        with table.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(format_table(rows))
    print(f"{len(rows)} runs written to {table}")


if __name__ == "__main__":
    main()

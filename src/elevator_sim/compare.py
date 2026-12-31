"""Compare allocators: run every seed, pattern and allocator. Writes table.csv (one row for each run) and
summary.csv (one row for each pattern and allocator, over all seeds).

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
from .metrics import summarize, total_times
from .model.building import SimulationConfig
from .sim.engine import Simulation


def compare(config: SimulationConfig, seeds, patterns, allocators, count: int, folder: Path):
    """Return one row for each run, and for each allocator its longest `allocate` call (seconds, run).

    All allocators get the same requests file. The files of each run stay in `folder`.
    """
    rows, longest = [], {}
    for pattern in patterns:
        for seed in seeds:
            seeded = replace(config, seed=seed)
            path = folder / f"{pattern}_{count}_seed{seed}.csv"
            write_requests(path, generate_requests(seeded, pattern, count))
            requests = load_requests(path, seeded)
            first = None  # the total times with the first allocator
            for allocator in allocators:
                output = folder / f"{path.stem}_{allocator}.csv"
                simulation = Simulation(seeded, ALLOCATORS[allocator]())
                simulation.run(requests).write_csv(output)
                longest[allocator] = max(longest.get(allocator, (0.0, "")), (simulation.max_allocate_s, path.stem))
                summary = summarize(output, path)
                values = {k: f"{v:.2f}" if isinstance(v, float) else v for k, v in summary.items()}
                values["served"] = ", ".join(f"{elevator} {n}" for elevator, n in summary["served"].items())
                totals = total_times(output, path)
                later, latest = ("", "") if first is None else (f"{v:.2f}" for v in later_than(first, totals))
                first = first or totals
                values |= {"later_percent": later, "latest_by_s": latest}
                rows.append({"pattern": pattern, "seed": seed, "allocator": allocator} | values)
    return rows, longest


def later_than(first: dict[str, float], other: dict[str, float]) -> tuple[float, float]:
    """The passengers who arrive later in `other` than in `first`: their percent, and the longest delay in seconds.

    Both runs have the same calls, so a longer total time is a later arrival. Rounded like the times in output.csv.
    """
    delays = [round(other[passenger] - first[passenger], 2) for passenger in first]
    later = [delay for delay in delays if delay > 0]
    return 100 * len(later) / len(delays), max(later, default=0.0)


def mean_rows(rows: list[dict]) -> list[dict]:
    """One row for each pattern and allocator, over all seeds. The comparisons are with the first allocator."""
    groups = {}
    for row in rows:
        groups.setdefault((row["pattern"], row["allocator"]), []).append(row)
    first_of = {}  # pattern -> the runs of its first allocator
    result = []
    for (pattern, allocator), runs in groups.items():

        def column(key):
            return [float(run[key]) for run in runs]

        def mean(key):
            return f"{sum(column(key)) / len(runs):.2f}"

        first = first_of.setdefault(pattern, runs)
        same = first is runs
        pairs = [(float(a["sum_total_s"]), float(b["sum_total_s"])) for a, b in zip(first, runs)]
        waits = [(float(a["max_wait_s"]), float(b["max_wait_s"])) for a, b in zip(first, runs)]
        result.append({
            "pattern": pattern, "allocator": allocator, "runs": len(runs),
            "mean_total_s": mean("mean_total_s"), "mean_wait_s": mean("mean_wait_s"),
            "mean_longest_wait_s": mean("max_wait_s"), "longest_wait_s": f"{max(column('max_wait_s')):.2f}",
            "retries": sum(int(run["retries"]) for run in runs),
            # The number of runs with a smaller sum, a larger sum, and a longer maximum wait
            "better": "" if same else sum(b < a for a, b in pairs),
            "worse": "" if same else sum(b > a for a, b in pairs),
            "longer_max_wait": "" if same else sum(b > a for a, b in waits),
            "later_percent": "" if same else mean("later_percent"),
            "latest_by_s": "" if same else f"{max(column('latest_by_s')):.2f}",
        })
    return result


def write_table(path: Path, rows: list[dict]) -> None:
    """Write the rows as CSV. Every system gets the same bytes."""
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def format_table(rows: list[dict]) -> str:
    """The rows as text, in columns."""
    lines = [list(rows[0])] + [[str(value) for value in row.values()] for row in rows]
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(text.ljust(width) for text, width in zip(line, widths)).rstrip() for line in lines)


def check_no_repeats(name: str, values: list) -> None:
    """A value given twice would count its runs twice, or pair runs of different seeds."""
    for value in values:
        if values.count(value) > 1:
            raise ValueError(f"{name}: {value} is given more than once")


def main(argv: list[str] | None = None) -> None:
    """Command line. The tables are written only after all runs succeeded."""
    parser = argparse.ArgumentParser(prog="elevator_sim.compare", description="Compare allocators in one table.")
    parser.add_argument("--config", type=Path, required=True, help="configuration file (JSON); its seed is not used")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--patterns", choices=PATTERNS, nargs="+", default=list(PATTERNS), help="default: all")
    parser.add_argument("--allocators", choices=ALLOCATORS, nargs="+", default=list(ALLOCATORS), help="default: all")
    parser.add_argument("--count", type=int, default=100, help="requests in each run, default: 100")
    parser.add_argument("--out", type=Path, default=Path("out/compare"), help="folder, default: out/compare")
    args = parser.parse_args(argv)
    try:
        check_no_repeats("--seeds", args.seeds)
        check_no_repeats("--patterns", args.patterns)
        check_no_repeats("--allocators", args.allocators)
        config = load_config(args.config)
        table, summary = args.out / "table.csv", args.out / "summary.csv"
        check_output(table, args.config)
        check_output(summary, args.config)
        rows, longest = compare(config, args.seeds, args.patterns, args.allocators, args.count, args.out)
        means = mean_rows(rows)
        write_table(table, rows)
        write_table(summary, means)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    print(format_table(rows), format_table(means), sep="\n\n")
    print(f"{len(rows)} runs written to {table} and {summary}")
    for allocator, (seconds, run) in longest.items():  # only printed: it is different in every run
        print(f"longest allocate time, {allocator}: {seconds * 1000:.3f} ms ({run})")


if __name__ == "__main__":
    main()

# Tests for the comparison script: one table row for each seed, pattern and allocator.
import csv
from pathlib import Path

import pytest

from elevator_sim.compare import main

CONFIG = Path(__file__).resolve().parents[1] / "config" / "example.config.json"


def compare(folder, *options):
    main(["--config", str(CONFIG), "--out", str(folder), *options])
    with (folder / "table.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_table_has_a_row_for_each_run(tmp_path, capsys):
    options = ["--seeds", "42", "7", "--patterns", "morning", "lunch", "--count", "20", "--allocators", "nearest"]
    rows = compare(tmp_path, *options)
    assert [(r["pattern"], r["seed"], r["allocator"], r["passengers"]) for r in rows] == [
        ("morning", "42", "nearest", "20"),
        ("morning", "7", "nearest", "20"),
        ("lunch", "42", "nearest", "20"),
        ("lunch", "7", "nearest", "20"),
    ]
    assert len({r["sum_total_s"] for r in rows}) == 4  # the seed and the pattern really change the run
    assert "sum_total_s" in capsys.readouterr().out
    first = (tmp_path / "table.csv").read_bytes()
    compare(tmp_path, *options)
    assert (tmp_path / "table.csv").read_bytes() == first


def test_same_numbers_as_results_md(tmp_path):
    """Nearest on `morning`, 100 calls, seed 42: the row that is saved in results.md."""
    row = compare(tmp_path, "--seeds", "42", "--patterns", "morning", "--count", "100")[0]
    assert row["served"] == "E1 88, E2 12"
    assert (row["retries"], row["mean_total_s"], row["max_wait_s"]) == ("2", "119.28", "255.74")


def test_bad_count_stops(tmp_path):
    with pytest.raises(SystemExit, match="error: count 0 must be at least 1"):
        compare(tmp_path, "--seeds", "1", "--count", "0")
    assert not (tmp_path / "table.csv").exists()


def test_table_cannot_be_written(tmp_path):
    """TC-49: found before the runs, so no file of a run is written."""
    (tmp_path / "table.csv").mkdir()
    with pytest.raises(SystemExit, match="error: "):
        compare(tmp_path, "--seeds", "1", "--count", "5")
    assert [path.name for path in tmp_path.iterdir()] == ["table.csv"]

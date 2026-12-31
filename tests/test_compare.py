# Tests for the comparison script: one table row for each seed, pattern and allocator.
import csv
from pathlib import Path

import pytest

from elevator_sim.compare import later_than, main, mean_rows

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


@pytest.mark.parametrize(
    "first, other, expected",
    [
        pytest.param({"R1": 10.0, "R2": 20.0}, {"R1": 13.5, "R2": 25.0}, (100.0, 5.0), id="all later, the worst counts"),
        pytest.param({"R1": 10.0, "R2": 20.0, "R3": 5.0, "R4": 5.0}, {"R1": 12.0, "R2": 1.0, "R3": 5.0, "R4": 4.0},
                     (25.0, 2.0), id="earlier and equal are not later"),
        pytest.param({"R1": 10.0}, {"R1": 10.01}, (100.0, 0.01), id="the smallest step of output.csv"),
        pytest.param({"R1": 0.3}, {"R1": 0.1 + 0.2}, (0.0, 0.0), id="float noise is not later"),
        pytest.param({"R1": 10.0}, {"R1": 9.0}, (0.0, 0.0), id="nobody is later"),
    ],
)
def test_later_than(first, other, expected):
    assert later_than(first, other) == pytest.approx(expected)


def test_table_compares_with_the_first_allocator(tmp_path):
    """The columns are empty for the first allocator. The saved files give the same values again."""
    nearest, insertion = compare(tmp_path, "--seeds", "42", "--patterns", "evening", "--count", "100", "--allocators", "nearest", "insertion")
    assert (nearest["later_percent"], nearest["latest_by_s"]) == ("", "")
    arrival = {}
    for allocator in ("nearest", "insertion"):
        with (tmp_path / f"evening_100_seed42_{allocator}.csv").open(encoding="utf-8", newline="") as file:
            # Ids of the generator have no "-", so the part before it is the passenger, also after a second call.
            arrival[allocator] = {
                r["request_id"].split("-")[0]: float(r["time_s"]) for r in csv.DictReader(file) if r["event"] == "DROPOFF"
            }
    delays = [round(arrival["insertion"][p] - arrival["nearest"][p], 2) for p in arrival["nearest"]]
    assert len(delays) == 100
    later = [delay for delay in delays if delay > 0]
    assert insertion["later_percent"] == f"{len(later):.2f}"
    assert insertion["latest_by_s"] == f"{max(later):.2f}"


def test_one_allocator_has_nothing_to_compare(tmp_path):
    (row,) = compare(tmp_path, "--seeds", "1", "--patterns", "lunch", "--count", "5", "--allocators", "insertion")
    assert (row["later_percent"], row["latest_by_s"]) == ("", "")


def run_row(allocator, total, wait, max_wait, retries, later="", latest=""):
    """A row of table.csv, with the columns that `mean_rows` reads."""
    return {"pattern": "lunch", "allocator": allocator, "sum_total_s": total, "mean_total_s": total, "mean_wait_s": wait,
            "max_wait_s": max_wait, "retries": retries, "later_percent": later, "latest_by_s": latest}


def test_mean_rows():
    """By hand, 3 seeds: Insertion has a smaller sum, then a larger one, then the same."""
    rows = [
        run_row("nearest", "10.00", "4.00", "8.00", 1), run_row("insertion", "7.00", "2.00", "9.00", 0, "10.00", "3.00"),
        run_row("nearest", "20.00", "5.00", "9.00", 2), run_row("insertion", "23.00", "6.00", "9.00", 1, "40.00", "8.50"),
        run_row("nearest", "30.00", "6.00", "10.00", 0), run_row("insertion", "30.00", "4.00", "12.00", 0, "0.00", "0.00"),
    ]
    assert mean_rows(rows) == [
        {"pattern": "lunch", "allocator": "nearest", "runs": 3, "mean_total_s": "20.00", "mean_wait_s": "5.00",
         "mean_longest_wait_s": "9.00", "longest_wait_s": "10.00", "retries": 3, "better": "", "worse": "",
         "longer_max_wait": "", "later_percent": "", "latest_by_s": ""},
        {"pattern": "lunch", "allocator": "insertion", "runs": 3, "mean_total_s": "20.00", "mean_wait_s": "4.00",
         "mean_longest_wait_s": "10.00", "longest_wait_s": "12.00", "retries": 1, "better": 1, "worse": 1,
         "longer_max_wait": 2, "later_percent": "16.67", "latest_by_s": "8.50"},
    ]


def test_summary_file_and_longest_allocate(tmp_path, capsys):
    """summary.csv has a row for each pattern and allocator. The computing time is only printed: it changes every run."""
    compare(tmp_path, "--seeds", "1", "2", "--patterns", "morning", "lunch", "--count", "5", "--allocators", "nearest", "insertion")
    with (tmp_path / "summary.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [(r["pattern"], r["allocator"], r["runs"]) for r in rows] == [
        ("morning", "nearest", "2"), ("morning", "insertion", "2"), ("lunch", "nearest", "2"), ("lunch", "insertion", "2"),
    ]
    printed = capsys.readouterr().out
    assert "longest allocate time, nearest: " in printed and "longest allocate time, insertion: " in printed
    assert "allocate" not in (tmp_path / "table.csv").read_text(encoding="utf-8")


def test_summary_cannot_be_written(tmp_path):
    """TC-49: like table.csv, found before the runs."""
    (tmp_path / "summary.csv").mkdir()
    with pytest.raises(SystemExit, match="error: "):
        compare(tmp_path, "--seeds", "1", "--count", "5")
    assert [path.name for path in tmp_path.iterdir()] == ["summary.csv"]


@pytest.mark.parametrize("repeated", [
    ["--allocators", "insertion", "nearest", "insertion"],
    ["--seeds", "1", "7", "1"],
    ["--patterns", "lunch", "lunch"],
])
def test_repeated_value_is_rejected(tmp_path, repeated):
    """TC-56: a value given twice would count runs twice, or pair runs of different seeds."""
    options = ["--seeds", "1", "7", "--patterns", "lunch", "--count", "5"]
    with pytest.raises(SystemExit, match=f"error: {repeated[0]}: {repeated[-1]} is given more than once"):
        compare(tmp_path, *options, *repeated)
    assert list(tmp_path.iterdir()) == []

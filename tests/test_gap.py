# Tests for the gap to the optimum (TC-59): all plans of a small case, and the methods against the best one.
import csv
from dataclasses import replace
from pathlib import Path

import pytest
from test_model import make_spec

from elevator_sim.__main__ import ALLOCATORS
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.gap import FixedPlan, best_plan, case, main, middle, run_sum, summary_rows
from elevator_sim.model.building import Building, SimulationConfig
from elevator_sim.model.elevator import BoardingTime
from elevator_sim.model.request import Request

ROOT = Path(__file__).resolve().parents[1]
S1 = ROOT / "tests" / "data" / "s1"


def test_best_plan_of_s1():
    """By hand (std.md section 4): R1 in E1 and R2 in E2 give 52.15. There are 2 x 2 plans."""
    config = load_config(S1 / "config.json")
    best, plan, plans = best_plan(config, load_requests(S1 / "requests.csv", config))
    assert best == pytest.approx(52.15, abs=0.005)
    assert (plan, plans) == ({"R1": "E1", "R2": "E2"}, 4)


def test_only_elevators_that_stop_at_both_floors():
    """In the contract example only E1 stops at floor 5."""
    config = load_config(ROOT / "config" / "example.config.json")
    _, plan, plans = best_plan(config, [Request("R1", 0.0, 5, 10), Request("R2", 1.0, 0, 10)])
    assert plans == 2
    assert plan["R1"] == "E1"


@pytest.mark.parametrize("name", ALLOCATORS)
def test_no_method_is_better_than_the_best_plan(name):
    config = load_config(S1 / "config.json")
    requests = load_requests(S1 / "requests.csv", config)
    best, _, _ = best_plan(config, requests)
    assert run_sum(config, ALLOCATORS[name](), requests) >= best - 1e-6


def test_middle():
    assert middle(list(range(10)), 4) == [3, 4, 5, 6]
    with pytest.raises(ValueError, match="10"):
        middle(list(range(10)), 11)


def test_gap_is_a_percent_of_the_best_plan(monkeypatch):
    """S1 by hand (std.md section 4): Nearest 98.97 against the best 52.15 is 89.8% more. Insertion is the best."""
    requests = load_requests(S1 / "requests.csv", load_config(S1 / "config.json"))
    monkeypatch.setattr("elevator_sim.gap.generate_requests", lambda config, pattern, count: requests)
    row = case(S1 / "config.json", "morning", 1, 2)
    assert (row["best_sum_s"], row["nearest_sum_s"]) == ("52.15", "98.97")
    assert float(row["nearest_gap_percent"]) == pytest.approx(89.8, abs=0.05)
    assert row["insertion_gap_percent"] == "0.00"


def test_summary_rows():
    """By hand: gaps of 0, 30 and 6 in building A, and -1 in building B."""
    gaps = [("A", 0), ("A", 30), ("A", 6), ("B", -1)]
    rows = [{"config": config} | {f"{name}_gap_percent": f"{gap:.2f}" for name in ALLOCATORS} for config, gap in gaps]
    summary = [tuple(row.values()) for row in summary_rows(rows) if row["allocator"] == "insertion"]
    assert summary == [
        # building, allocator, cases, mean, largest, at the best plan, below it
        ("A", "insertion", 3, "12.00", "30.00", 1, 0),
        ("B", "insertion", 1, "-1.00", "-1.00", 0, 1),
        ("all", "insertion", 4, "8.75", "30.00", 1, 1),
    ]


@pytest.mark.parametrize("second, expected", [("E1", 16.62 + 45.85), ("E2", 16.62 + 16.62)])
def test_who_is_left_behind_stays_in_the_plan(second, expected):
    """TC-29: with one place, R2 is left behind and calls again as R2-2. The plan gives it the same elevator."""
    spec = replace(make_spec(tuple(range(6))), max_persons=1, boarding_time_s=BoardingTime(1.2, 0, 0))
    config = SimulationConfig(1, Building("B", spec.floors, (spec, replace(spec, id="E2"))))
    requests = [Request("R1", 0.0, 0, 5), Request("R2", 0.0, 0, 5)]
    assert run_sum(config, FixedPlan({"R1": "E1", "R2": second}), requests) == pytest.approx(expected, abs=0.015)


def test_table(tmp_path, capsys):
    options = ["--configs", str(ROOT / "config" / "identical.config.json"), "--seeds", "100", "101"]
    main([*options, "--patterns", "lunch", "--size", "4", "--out", str(tmp_path / "gap.csv")])
    with (tmp_path / "gap.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert [(r["config"], r["pattern"], r["seed"], r["plans"]) for r in rows] == [
        ("identical", "lunch", "100", "16"),
        ("identical", "lunch", "101", "16"),
    ]
    assert all(float(r[f"{name}_gap_percent"]) >= 0 for r in rows for name in ALLOCATORS)
    assert "insertion" in capsys.readouterr().out

# Tests for the gap to the optimum (TC-59): all plans of a small case, and the methods against the best one.
import csv
from pathlib import Path

import pytest

from elevator_sim.__main__ import ALLOCATORS
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.gap import best_plan, main, middle, run_sum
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

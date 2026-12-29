# Reference scenario S1 (std.md section 4): Nearest gives the rows computed by hand, and Insertion is not worse.
from pathlib import Path

import pytest

from elevator_sim.__main__ import main
from elevator_sim.metrics import summarize

S1 = Path(__file__).parent / "data" / "s1"


def run_s1(allocator, folder):
    output = folder / f"{allocator}.csv"
    files = ["--config", str(S1 / "config.json"), "--requests", str(S1 / "requests.csv")]
    main([*files, "--allocator", allocator, "--out", str(output)])
    return output


def test_s1_golden(tmp_path):
    """TC-33."""
    lines = run_s1("nearest", tmp_path).read_text(encoding="utf-8").splitlines()
    assert lines == (S1 / "expected_output.csv").read_text(encoding="utf-8").splitlines()


def test_s1_insertion(tmp_path):
    """TC-34. By hand: Nearest 29.12 + 69.85, Insertion 29.12 + 23.03, because E2 takes R2."""
    nearest, insertion = (summarize(run_s1(a, tmp_path), S1 / "requests.csv") for a in ("nearest", "insertion"))
    assert insertion["sum_total_s"] <= nearest["sum_total_s"]
    assert nearest["sum_total_s"] == pytest.approx(98.97, abs=0.005)
    assert insertion["sum_total_s"] == pytest.approx(52.15, abs=0.005)
    assert insertion["served"] == {"E1": 1, "E2": 1}

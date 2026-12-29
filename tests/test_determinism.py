# TC-32: the same inputs give the same files, byte by byte (NFR-01). Another seed gives other requests.
from dataclasses import replace
from pathlib import Path

import pytest

from elevator_sim.__main__ import main as run
from elevator_sim.formats.config_loader import load_config
from elevator_sim.formats.generator import generate_requests
from elevator_sim.formats.generator import main as generate

EXAMPLE = Path(__file__).resolve().parents[1] / "config" / "example.config.json"


@pytest.mark.parametrize("pattern", ["morning", "lunch", "evening", "day"])
def test_same_bytes(tmp_path, pattern):
    files = []
    for name in ("first", "second"):
        requests, output = tmp_path / name / "requests.csv", tmp_path / name / "output.csv"
        generate(["--config", str(EXAMPLE), "--pattern", pattern, "--count", "60", "--out", str(requests)])
        run(["--config", str(EXAMPLE), "--requests", str(requests), "--out", str(output)])
        files.append((requests.read_bytes(), output.read_bytes()))
    assert files[0] == files[1]


def test_seed_changes_the_requests():
    config = load_config(EXAMPLE)
    assert generate_requests(config, "morning", 20) != generate_requests(replace(config, seed=43), "morning", 20)

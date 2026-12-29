# The same inputs give the same files, byte by byte (TC-32, NFR-01), at any speed (TC-37) and in any steps (TC-47).
from dataclasses import replace
from pathlib import Path

import pytest

from elevator_sim.__main__ import ALLOCATORS
from elevator_sim.__main__ import main as run
from elevator_sim.formats.config_loader import load_config
from elevator_sim.formats.generator import generate_requests
from elevator_sim.formats.generator import main as generate
from elevator_sim.sim.engine import Simulation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"
SAMPLE = ROOT / "data" / "requests_sample.csv"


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


def test_speed(tmp_path):
    """TC-37: the speed does not change the output (NFR-05)."""
    files = []
    for speed in ("1", "1000"):
        output = tmp_path / f"{speed}.csv"
        run(["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--speed", speed, "--out", str(output)])
        files.append(output.read_bytes())
    assert files[0] == files[1]


@pytest.mark.parametrize("speed", ["0", "0.5", "1001", "-1", "nan", "fast"])
def test_bad_speed(speed, tmp_path, capsys):
    """The range is 1 to 1000 (NFR-05). Nothing is written."""
    output = tmp_path / "output.csv"
    with pytest.raises(SystemExit):
        run(["--config", str(EXAMPLE), "--requests", str(SAMPLE), "--speed", speed, "--out", str(output)])
    assert "--speed" in capsys.readouterr().err
    assert not output.exists()


@pytest.mark.parametrize("allocator", ALLOCATORS)
@pytest.mark.parametrize("step_s", [0.33, 7.0, 100.0])
def test_steps_give_the_same_rows(step_s, allocator):
    """TC-47: the GUI advances in small steps and reads a snapshot in each. The rows equal those of `run`.

    3 places, so that elevators are full and passengers call again.
    """
    config = load_config(EXAMPLE)
    specs = tuple(replace(e, max_persons=3) for e in config.elevators)
    config = replace(config, building=replace(config.building, elevators=specs))
    requests = generate_requests(config, "evening", 60)
    simulation = Simulation(config, ALLOCATORS[allocator]())
    simulation.start(requests)
    while not simulation.advance(simulation.time_s + step_s):
        simulation.snapshot()
    assert simulation.log.rows == Simulation(config, ALLOCATORS[allocator]()).run(requests).rows

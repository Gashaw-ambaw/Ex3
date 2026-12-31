# Tests for the building files in config/: each one follows the contract and works with the generator.
from pathlib import Path

import pytest

from elevator_sim.formats.config_loader import load_config
from elevator_sim.formats.generator import PATTERNS, generate_requests

CONFIG = Path(__file__).resolve().parents[1] / "config"
BUILDINGS = ["example", "identical", "low", "small_cars", "tall"]


def test_no_other_building():
    """A new file in config/ must be added here, so that it is checked too."""
    assert sorted(path.name for path in CONFIG.iterdir()) == [f"{name}.config.json" for name in BUILDINGS]


@pytest.mark.parametrize("name", BUILDINGS)
def test_building_is_valid(name):
    config = load_config(CONFIG / f"{name}.config.json")
    for pattern in PATTERNS:
        assert len(generate_requests(config, pattern, 100)) == 100


def test_identical_elevators():
    """Only the id is different, so ties are common."""
    first, second = load_config(CONFIG / "identical.config.json").elevators
    assert {k for k, v in vars(first).items() if v != vars(second)[k]} == {"id"}


def test_small_cars_change_only_the_capacity():
    example, small = (load_config(CONFIG / f"{name}.config.json").elevators for name in ("example", "small_cars"))
    for old, new in zip(example, small, strict=True):
        assert {k for k, v in vars(old).items() if v != vars(new)[k]} == {"max_persons"}
        assert new.max_persons == 4

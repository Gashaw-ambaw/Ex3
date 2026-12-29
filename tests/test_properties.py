# Property test on generated requests (TC-31): what must be true for every run, with both allocators.
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from elevator_sim.__main__ import ALLOCATORS
from elevator_sim.formats.config_loader import load_config
from elevator_sim.formats.generator import PATTERNS, generate_requests
from elevator_sim.formats.output import original_id
from elevator_sim.sim.engine import Simulation

CONFIG = load_config(Path(__file__).resolve().parents[1] / "config" / "example.config.json")
PLACES = 3  # few places, so that elevators are full


@pytest.mark.parametrize("allocator", ALLOCATORS)
@pytest.mark.parametrize("seed", range(20))
def test_properties(seed, allocator):
    specs = tuple(replace(e, max_persons=PLACES) for e in CONFIG.building.elevators)
    config = replace(CONFIG, seed=seed, building=replace(CONFIG.building, elevators=specs))
    requests = generate_requests(config, list(PATTERNS)[seed % len(PATTERNS)], 40)
    rows = Simulation(config, ALLOCATORS[allocator]()).run(requests).rows

    load, times, ids = Counter(), {}, {r.request_id for r in requests}
    for row in rows:
        load[row["elevator_id"]] += {"ASSIGN": 0, "PICKUP": 1, "DROPOFF": -1}[row["event"]]
        assert 0 <= load[row["elevator_id"]] <= PLACES
        times.setdefault(original_id(row["request_id"], ids), {}).setdefault(row["event"], row["time_s"])
    assert set(times) == ids
    for passenger in times.values():
        assert passenger["ASSIGN"] <= passenger["PICKUP"] <= passenger["DROPOFF"]
    assert Simulation(config, ALLOCATORS[allocator]()).run(requests).rows == rows

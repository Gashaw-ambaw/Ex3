# Smoke tests: the package imports, and the sample files have the contract shape.
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]


def test_package_imports():
    import elevator_sim  # noqa: F401
    from elevator_sim.allocation import nearest  # noqa: F401
    from elevator_sim.comm import __name__ as _comm  # noqa: F401
    from elevator_sim.formats import config_loader, generator, output  # noqa: F401
    from elevator_sim.gui import __name__ as _gui  # noqa: F401
    from elevator_sim.model import building, elevator, request  # noqa: F401
    from elevator_sim.sim import engine  # noqa: F401


def test_example_config_matches_schema():
    schema = json.loads((ROOT / "docs/contract/elevator-contract.schema.json").read_text(encoding="utf-8"))
    config = json.loads((ROOT / "config/example.config.json").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(config)


def test_requests_sample_header():
    first_line = (ROOT / "data/requests_sample.csv").read_text(encoding="utf-8").splitlines()[0]
    assert first_line == "request_id,time_s,src,dst"

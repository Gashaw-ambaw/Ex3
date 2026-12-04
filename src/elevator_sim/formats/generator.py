"""Request generator (stub)."""
from __future__ import annotations

from ..model.request import Request


def generate_requests(config: dict) -> list[Request]:
    """Generate time-based requests from the config, using its `seed`. Sorted by time_s, then request_id."""
    raise NotImplementedError

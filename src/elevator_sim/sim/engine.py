"""Simulator (stub)."""
from __future__ import annotations

from ..allocation.base import Allocator
from ..model.request import Request


class Simulator:
    """Virtual-clock simulator. Owns all randomness, driven by the config `seed`."""

    def __init__(self, config: dict, allocator: Allocator) -> None:
        self.config = config
        self.allocator = allocator
        self.seed: int = config["seed"]
        self.now_s: float = 0.0  # virtual time, seconds since t=0

    def run(self, requests: list[Request]) -> list[dict]:
        """Replay requests in time order and return output rows."""
        raise NotImplementedError

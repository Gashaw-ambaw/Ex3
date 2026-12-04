"""Nearest-elevator allocator (stub)."""
from __future__ import annotations

from ..model.elevator import ElevatorState
from ..model.request import Request, Response
from .base import Allocator


class NearestAllocator(Allocator):
    """First simple algorithm: nearest suitable elevator. Not implemented yet."""

    def init(self, config: dict) -> None:
        raise NotImplementedError

    def on_state(self, state: ElevatorState) -> None:
        raise NotImplementedError

    def on_request(self, request: Request) -> Response:
        raise NotImplementedError

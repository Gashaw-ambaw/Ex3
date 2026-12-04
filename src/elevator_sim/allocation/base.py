"""Allocator interface."""
from __future__ import annotations

from abc import ABC, abstractmethod

from ..model.elevator import ElevatorState
from ..model.request import Request, Response


class Allocator(ABC):
    """Online allocator: sees one request at a time, never future requests."""

    @abstractmethod
    def init(self, config: dict) -> None:
        """Receive the SimulationConfig once, before any request."""
        raise NotImplementedError

    @abstractmethod
    def on_state(self, state: ElevatorState) -> None:
        """Receive an ElevatorState report and correct the internal model."""
        raise NotImplementedError

    @abstractmethod
    def on_request(self, request: Request) -> Response:
        """Answer a Request with the assigned elevator (final)."""
        raise NotImplementedError

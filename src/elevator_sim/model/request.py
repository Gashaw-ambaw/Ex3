"""Request (contract section 9) and Response (section 10)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    """One passenger call: at `time_s`, from floor `src` to floor `dst`."""

    request_id: str
    time_s: float
    src: int
    dst: int


@dataclass(frozen=True)
class Response:
    """Allocator answer: which elevator serves the request."""

    request_id: str
    elevator_id: str

"""Pace of the view: turns real seconds into virtual seconds, with speed and pause. No tkinter here."""
from __future__ import annotations

MIN_SPEED, MAX_SPEED = 1, 1000  # NFR-05
MAX_FRAME_S = 0.1  # the most real time one frame counts, so a frozen or dragged window does not jump


class Pace:
    """How fast the window follows the run. It never changes the run itself (D13)."""

    def __init__(self, speed: float) -> None:
        """Start running, at `speed` virtual seconds per real second."""
        self.speed = speed
        self.paused = False

    def virtual_s(self, real_s: float) -> float:
        """Virtual seconds to advance after a frame of `real_s` real seconds."""
        return 0.0 if self.paused else min(real_s, MAX_FRAME_S) * self.speed

    def toggle_pause(self) -> None:
        """Pause, or go on."""
        self.paused = not self.paused

    def faster(self) -> None:
        """Double the speed, up to the maximum."""
        self.speed = min(self.speed * 2, MAX_SPEED)

    def slower(self) -> None:
        """Halve the speed, down to the minimum."""
        self.speed = max(self.speed / 2, MIN_SPEED)

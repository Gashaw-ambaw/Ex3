"""Channels to the board: send a text line, receive a text line. Now USB only."""
from __future__ import annotations

from time import monotonic

BAUD_RATE = 115200  # the board's own USB port ignores it, but pyserial needs a value
POLL_S = 0.1  # the longest single read, so the time limit is checked often
WRITE_S = 2


class UsbChannel:
    """Lines over a USB serial port. An unplugged board raises OSError."""

    def __init__(self, port: str) -> None:
        """Open the port. pyserial is imported only here, so other runs do not need it."""
        try:
            import serial
        except ImportError:
            raise ValueError("--board usb needs pyserial: python -m pip install pyserial") from None
        self._serial = serial.Serial(port, BAUD_RATE, timeout=POLL_S, write_timeout=WRITE_S)
        self._received = b""

    def send(self, line: str) -> None:
        """Send one line."""
        self._serial.write(line.encode() + b"\n")

    def receive(self, timeout_s: float) -> str | None:
        """The next line, or None if no full line arrives in time. Half a line is kept for the next call."""
        end = monotonic() + timeout_s
        while b"\n" not in self._received:
            if monotonic() >= end:
                return None
            self._received += self._serial.read(self._serial.in_waiting or 1)
        line, self._received = self._received.split(b"\n", 1)
        return line.decode("utf-8", "replace").strip()

    def close(self) -> None:
        """Close the port. The board stays on, ready for the next run."""
        self._serial.close()

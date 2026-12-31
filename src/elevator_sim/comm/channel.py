"""Channels to the board, over USB or WiFi: send a text line, receive a text line."""
from __future__ import annotations

import select
import socket
import threading
from time import monotonic

BAUD_RATE = 115200  # the board's own USB port ignores it, but pyserial needs a value
POLL_S = 0.1  # the longest single read, so the time limit is checked often
WRITE_S = 2
WIFI_PORT = 3333  # the same as in firmware/esp32/wifi.py
CONNECT_S = 3
BEAT_S = 5  # WiFi: how often to show the board that this program is there; it gives up after 15 s of silence


class _LineChannel:
    """Makes lines from the bytes that `_read` gives."""

    _received = b""

    def receive(self, timeout_s: float) -> str | None:
        """The next line, or None if no full line arrives in time. Half a line is kept for the next call."""
        end = monotonic() + timeout_s
        while b"\n" not in self._received:
            if monotonic() >= end:
                return None
            self._received += self._read()
        line, self._received = self._received.split(b"\n", 1)
        return line.decode("utf-8", "replace").strip()


class UsbChannel(_LineChannel):
    """Lines over a USB serial port. An unplugged board raises OSError."""

    def __init__(self, port: str) -> None:
        """Open the port. pyserial is imported only here, so other runs do not need it."""
        try:
            import serial
        except ImportError:
            raise ValueError("--board usb needs pyserial: python -m pip install pyserial") from None
        # exclusive: on macOS and Linux two programs could open the same port, and their runs would mix
        self._serial = serial.Serial(port, BAUD_RATE, timeout=POLL_S, write_timeout=WRITE_S, exclusive=True)

    def send(self, line: str) -> None:
        """Send one line."""
        self._serial.write(line.encode() + b"\n")

    def _read(self) -> bytes:
        return self._serial.read(self._serial.in_waiting or 1)

    def close(self) -> None:
        """Close the port. The board stays on, ready for the next run."""
        self._serial.close()


class WifiChannel(_LineChannel):
    """Lines over one TCP connection. A lost connection raises OSError, or nothing arrives any more."""

    def __init__(self, ip: str, port: int = WIFI_PORT) -> None:
        """Connect to the board."""
        self._socket = socket.create_connection((ip, port), CONNECT_S)
        self._socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # send small messages at once
        self._socket.settimeout(WRITE_S)
        self._sending = threading.Lock()  # one line at a time
        self._closed = threading.Event()
        threading.Thread(target=self._beat, daemon=True).start()

    def send(self, line: str) -> None:
        """Send one line."""
        with self._sending:
            self._socket.sendall(line.encode() + b"\n")

    def _beat(self) -> None:
        """Send empty lines, also while the run is paused, so the board knows that the PC is not gone."""
        while not self._closed.wait(BEAT_S):
            try:
                self.send("")
            except OSError:  # the run finds it out by itself, at its next message
                return

    def _read(self) -> bytes:
        if not select.select([self._socket], [], [], POLL_S)[0]:
            return b""
        data = self._socket.recv(4096)
        if not data:
            raise ConnectionError("the board closed the connection")
        return data

    def close(self) -> None:
        """Close the connection. This also frees the board."""
        self._closed.set()
        self._socket.close()

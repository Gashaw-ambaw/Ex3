# Tests of the USB channel with a fake `serial` module, so they run without a board and without pyserial.
import sys
from types import SimpleNamespace

import pytest

from elevator_sim.comm.channel import UsbChannel


class FakeSerial:
    """A port that gives its `parts` one by one. An exception in the list is raised."""

    def __init__(self, port, baudrate, timeout, write_timeout, exclusive=False):
        self.port, self.parts, self.written, self.closed = port, [], b"", False
        self.exclusive = exclusive

    @property
    def in_waiting(self):
        return 0

    def read(self, size):
        part = self.parts.pop(0) if self.parts else b""
        if isinstance(part, Exception):
            raise part
        return part

    def write(self, data):
        self.written += data

    def close(self):
        self.closed = True


@pytest.fixture
def usb(monkeypatch):
    ports = []

    def open_port(*args, **kwargs):
        ports.append(FakeSerial(*args, **kwargs))
        return ports[-1]

    monkeypatch.setitem(sys.modules, "serial", SimpleNamespace(Serial=open_port))
    channel = UsbChannel("COM99")
    return channel, ports[0]


def test_lines_in_pieces(usb):
    channel, port = usb
    port.parts = [b"one", b" line\r\ntwo\r\nth", b"ree\r\n"]
    assert [channel.receive(1) for _ in range(3)] == ["one line", "two", "three"]


def test_bad_bytes_do_not_stop_the_reading(usb):
    channel, port = usb
    port.parts = [b"\xff\xfe boot\r\n"]
    assert channel.receive(1).endswith("boot")


def test_nothing_arrives(usb):
    channel, port = usb
    port.parts = [b"half a line"]
    assert channel.receive(0.02) is None
    port.parts = [b" ends\n"]
    assert channel.receive(1) == "half a line ends"


def test_send_and_close(usb):
    channel, port = usb
    channel.send('{"type": "ping"}')
    channel.close()
    assert port.port == "COM99"
    assert port.written == b'{"type": "ping"}\n'
    assert port.closed


def test_unplugged(usb):
    """pyserial raises SerialException, which is an OSError."""
    channel, port = usb
    port.parts = [OSError("device disconnected")]
    with pytest.raises(OSError, match="disconnected"):
        channel.receive(1)


def test_no_pyserial(monkeypatch):
    monkeypatch.setitem(sys.modules, "serial", None)
    with pytest.raises(ValueError, match="pip install pyserial"):  # not an OSError: trying again does not help
        UsbChannel("COM99")


def test_port_is_locked(usb):
    """On macOS a second program could open the same port and mix the two runs. Windows always locks it."""
    assert usb[1].exclusive is True

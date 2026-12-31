# A board without hardware: the real board files, built by install.py, run in another Python process (its real main.py).
# USB is a pipe to that process, and WiFi is TCP inside this computer. Only the modules `machine` and `network` are fake.
import importlib.util
import json
import queue
import socket
import subprocess
import sys
import threading
from pathlib import Path

from elevator_sim.comm.channel import WifiChannel

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware" / "esp32"
NAME, PASSWORD = "Made-up network", "made-up password"  # never real ones
NOT_FOUND, WRONG_PASSWORD = 201, 202  # the numbers of MicroPython on the ESP32

# The network is up, unless the folder has a file like down_201
START = f"""
import _thread, os, sys, types
sys.stdin.reconfigure(errors="strict")  # like MicroPython: bytes that are not UTF-8 raise UnicodeError
sys.path.append(os.getcwd())  # append: the board's __future__.py stays hidden
class WLAN:
    PM_NONE = 0
    def __init__(self, interface): pass
    def active(self, on): pass
    def config(self, **options): assert options == {{"pm": 0}}
    def connect(self, name, password): assert (name, password) == ({NAME!r}, {PASSWORD!r})
    def status(self): return next((code for code in (201, 202, 203) if os.path.exists(f"down_{{code}}")), 1010)
    def isconnected(self): return self.status() == 1010
    def ifconfig(self): return ("127.0.0.1", "", "", "")
sys.modules["machine"] = types.SimpleNamespace(freq=lambda hz: None)
sys.modules["network"] = types.SimpleNamespace(
    WLAN=WLAN, STA_IF=0, STAT_CONNECTING=1001, STAT_NO_AP_FOUND=201, STAT_WRONG_PASSWORD=202)
_thread.stack_size = lambda size: None  # the board's size is too small for normal Python
import wifi
wifi.PORT, wifi.SILENT_S, wifi.RETRY_S = int(sys.argv[1]), 1, 0.05
import main
"""


def load_install():
    """The script firmware/esp32/install.py as a module. It is not in a package."""
    spec = importlib.util.spec_from_file_location("board_install", FIRMWARE / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BoardProcess:
    """A running board, and the channel to its USB. `wifi_file` is the text of its wifi.json, or None for no file.

    `down`: the network is not there at the start, and this is the reason.
    """

    def __init__(self, folder: Path, wifi_file: str | None = None, down: int | None = None) -> None:
        load_install().build(folder)
        self.folder = folder
        if wifi_file is not None:
            (folder / "wifi.json").write_text(wifi_file, encoding="utf-8")
        if down is not None:
            self.network_down(down)
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            self.port = free.getsockname()[1]
        # -I: no PYTHONPATH, so the PC package cannot be found
        self.process = subprocess.Popen(
            [sys.executable, "-I", "-u", "-X", "utf8", "-c", START, str(self.port)], cwd=folder,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
        )
        self.lines, self.seen = queue.Queue(), []
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self) -> None:
        for line in self.process.stdout:
            self.seen.append(line)
            self.lines.put(line.strip())

    def send(self, line: str) -> None:
        self.process.stdin.write(line + "\n")
        self.process.stdin.flush()

    def send_bytes(self, data: bytes) -> None:
        """Send over USB bytes that may not be text."""
        self.process.stdin.buffer.write(data)
        self.process.stdin.buffer.flush()

    def receive(self, timeout_s: float) -> str | None:
        try:
            return self.lines.get(timeout=timeout_s)
        except queue.Empty:
            return None

    def close(self) -> None:
        """Do nothing, like the real board: it stays on after the PC closes the port."""

    def wifi(self) -> WifiChannel:
        """A new WiFi connection to this board."""
        return WifiChannel("127.0.0.1", self.port)

    def network_down(self, code: int = NOT_FOUND) -> None:
        (self.folder / f"down_{code}").touch()

    def network_up(self) -> None:
        for file in self.folder.glob("down_*"):
            file.unlink()

    def stop(self) -> None:
        self.process.kill()
        self.process.wait()
        self.reader.join()
        self.process.stdin.close()
        self.process.stdout.close()


def wifi_board(folder: Path) -> BoardProcess:
    """A board that joins the made-up network."""
    return BoardProcess(folder, json.dumps({"ssid": NAME, "password": PASSWORD}))

"""Runs on the PC: copies the board's files with mpremote, copies the WiFi file, or shows the board's IP address.

Example: python firmware/esp32/install.py --port COM8
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "src"
ALLOCATION = SOURCE / "elevator_sim" / "allocation"
WAIT_S = 20  # how long --show-ip waits for the board to start and to join the network
ASK_S = 1  # how long to wait for one answer


def build(folder: Path) -> None:
    """Create `folder` with everything the board needs. The algorithm is copied from the PC package, unchanged."""
    package = folder / "elevator_sim"
    shutil.copytree(HERE / "model", package / "model", ignore=shutil.ignore_patterns("__pycache__"))
    (package / "allocation").mkdir()
    for name in ("__init__.py", "candidates.py", "elevator_model.py", "insertion.py"):
        shutil.copy(ALLOCATION / name, package / "allocation" / name)
    (package / "__init__.py").write_text('"""The part of elevator_sim that runs on the board."""\n', encoding="utf-8")
    # The files start with `from __future__ import annotations`, and MicroPython has no such module
    (folder / "__future__.py").write_text("# Stub for MicroPython\nannotations = None\n", encoding="utf-8")
    for name in ("server.py", "wifi.py", "main.py"):
        shutil.copy(HERE / name, folder / name)


def check_wifi_file(path: Path) -> None:
    """Stop if the file is not right. The message never shows what is in it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        good = isinstance(data["ssid"], str) and isinstance(data["password"], str)
    except OSError:
        raise SystemExit("error: cannot read the WiFi file (wifi.json)") from None
    except (ValueError, KeyError, TypeError):
        good = False
    if not good:
        raise SystemExit('error: wifi.json must be {"ssid": "...", "password": "..."}, saved as UTF-8 without BOM')


def show_ip(open_channel, wait_s: float = WAIT_S) -> None:
    """Ask the board over USB, and print its IP address, or why it has none. After an install it needs time to start."""
    end = time.monotonic() + wait_s
    status, problem = None, "is this version installed on it?"
    while not (status and status["ip"]) and time.monotonic() < end:
        channel = None
        try:
            channel = open_channel()
            status = _wifi_status(channel) or status
        except OSError as error:
            problem = error
        finally:
            if channel is not None:
                channel.close()
        if not (status and status["ip"]):
            time.sleep(min(ASK_S, 0.5))
    if status is None:
        raise SystemExit(f"error: no answer from the board: {problem}")
    print(f"the board's IP address: {status['ip']}" if status["ip"] else f"no IP address: {status['state']}")


def _wifi_status(channel) -> dict | None:
    """The board's answer, or None. Other lines are left from another run."""
    channel.send("")
    channel.send('{"type":"wifi"}')
    end = time.monotonic() + ASK_S
    while (left_s := end - time.monotonic()) > 0:
        line = channel.receive(left_s) or ""
        if line.startswith("@EX3 "):
            try:
                message = json.loads(line.removeprefix("@EX3 "))
            except ValueError:
                continue
            if message.get("type") == "wifi":
                return message
    return None


def main() -> None:
    """Build in a temporary folder, copy to the board, and restart it so that main.py runs."""
    parser = argparse.ArgumentParser(description="Copy the allocator to a board that has MicroPython.")
    parser.add_argument("--port", required=True, help="for example COM8, or /dev/cu.usbmodem1101 on macOS")
    parser.add_argument("--wifi", type=Path, metavar="FILE", help="also copy this file with the network's name and password")
    parser.add_argument("--show-ip", action="store_true", help="only show the board's IP address, and copy nothing")
    args = parser.parse_args()
    if args.show_ip:
        if args.wifi:
            parser.error("--show-ip copies nothing: run it after --wifi")
        sys.path.insert(0, str(SOURCE))
        from elevator_sim.comm.channel import UsbChannel

        try:
            show_ip(lambda: UsbChannel(args.port))
        except ValueError as error:  # no pyserial
            raise SystemExit(f"error: {error}") from None
        return
    if args.wifi:
        check_wifi_file(args.wifi)
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "board"
        build(folder)
        files = [str(path) for path in sorted(folder.iterdir())]
        command = [sys.executable, "-m", "mpremote", "connect", args.port, "fs", "cp", "-r", *files, ":"]
        if args.wifi:
            command += ["+", "fs", "cp", str(args.wifi), ":wifi.json"]
        done = subprocess.run([*command, "+", "reset"])
    if done.returncode:
        raise SystemExit("error: the copy failed (is mpremote installed, and is the port right and free?)")


if __name__ == "__main__":
    main()

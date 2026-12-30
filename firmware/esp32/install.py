"""Runs on the PC: collects the board's files and copies them to the board with mpremote.

Example: python firmware/esp32/install.py --port COM8
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOCATION = HERE.parents[1] / "src" / "elevator_sim" / "allocation"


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
    for name in ("server.py", "main.py"):
        shutil.copy(HERE / name, folder / name)


def main() -> None:
    """Build in a temporary folder, copy to the board, and restart it so that main.py runs."""
    parser = argparse.ArgumentParser(description="Copy the allocator to a board that has MicroPython.")
    parser.add_argument("--port", required=True, help="for example COM8, or /dev/cu.usbmodem1101 on macOS")
    port = parser.parse_args().port
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "board"
        build(folder)
        files = [str(path) for path in sorted(folder.iterdir())]
        mpremote = [sys.executable, "-m", "mpremote", "connect", port]
        done = subprocess.run([*mpremote, "fs", "cp", "-r", *files, ":", "+", "reset"])
    if done.returncode:
        raise SystemExit("error: the copy failed (is mpremote installed, and is the port right and free?)")


if __name__ == "__main__":
    main()

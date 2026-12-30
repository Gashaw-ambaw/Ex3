# A board without hardware: the real board files, built by install.py, run in another Python process.
# Python lines go in and out through pipes, with the same three methods as UsbChannel.
import importlib.util
import queue
import subprocess
import sys
import threading
from pathlib import Path

FIRMWARE = Path(__file__).resolve().parents[1] / "firmware" / "esp32"


def load_install():
    """The script firmware/esp32/install.py as a module. It is not in a package."""
    spec = importlib.util.spec_from_file_location("board_install", FIRMWARE / "install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BoardProcess:
    """A channel to a process that runs server.py with the board's version of `model`."""

    def __init__(self, folder: Path) -> None:
        load_install().build(folder)
        # -I: no PYTHONPATH, so the PC package cannot be found. append: the board's __future__.py stays hidden
        code = "import sys; sys.path.append(sys.argv[1]); import server; server.serve()"
        self.process = subprocess.Popen(
            [sys.executable, "-I", "-u", "-X", "utf8", "-c", code, str(folder)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
        )
        self.lines = queue.Queue()
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self) -> None:
        for line in self.process.stdout:
            self.lines.put(line.strip())

    def send(self, line: str) -> None:
        self.process.stdin.write(line + "\n")
        self.process.stdin.flush()

    def receive(self, timeout_s: float) -> str | None:
        try:
            return self.lines.get(timeout=timeout_s)
        except queue.Empty:
            return None

    def close(self) -> None:
        """Do nothing, like the real board: it stays on after the PC closes the port."""

    def stop(self) -> None:
        self.process.kill()
        self.process.wait()
        self.reader.join()
        self.process.stdin.close()
        self.process.stdout.close()

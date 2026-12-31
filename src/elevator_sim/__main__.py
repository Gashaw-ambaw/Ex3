"""Command line: run one simulation, write output.csv and print the summary. Example: python -m elevator_sim --help"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from .allocation.insertion import InsertionAllocator
from .allocation.nearest import NearestAllocator
from .allocation.scan_eta import ScanEtaAllocator
from .comm import channel, link
from .formats.config_loader import load_config, load_requests
from .formats.output import check_output
from .gui.pace import MAX_SPEED, MIN_SPEED
from .metrics import format_summary, summarize
from .sim.engine import ALLOCATE_LIMIT_S, Simulation

ALLOCATORS = {"nearest": NearestAllocator, "insertion": InsertionAllocator, "scan_eta": ScanEtaAllocator}
BOARD = "esp32"  # Insertion on the board. Not in ALLOCATORS, because it needs hardware


def _speed(text: str) -> float:
    """The value of --speed, checked against its range (NFR-05)."""
    speed = float(text)
    if not MIN_SPEED <= speed <= MAX_SPEED:
        raise argparse.ArgumentTypeError(f"must be from {MIN_SPEED} to {MAX_SPEED}")
    return speed


def _board(text: str) -> tuple[str, str]:
    """The two parts of the value of --board, for example usb and COM8 in usb:COM8."""
    kind, _, address = text.partition(":")
    if kind not in ("usb", "wifi") or not address:
        raise argparse.ArgumentTypeError("must be usb:<port> or wifi:<IP>, for example usb:COM8 or wifi:192.168.1.20")
    return kind, address


def _connect(kind: str, address: str) -> link.Link:
    """Wait for the board on this USB port or IP address."""
    print(f"waiting for the board on {address}")
    open_channel = channel.UsbChannel if kind == "usb" else channel.WifiChannel
    return link.connect(lambda: open_channel(address))


def _show(simulation: Simulation, speed: float, title: str) -> None:
    """Open the window. tkinter is imported only here, so a run without --gui does not need it (FR-14)."""
    try:
        from .gui.window import show
    except ImportError as error:
        raise OSError(f"--gui needs tkinter: {error}") from None
    show(simulation, speed, title)


def main(argv: list[str] | None = None) -> None:
    """Read the inputs, run, and write the output. Bad input stops the program before the run."""
    parser = argparse.ArgumentParser(prog="elevator_sim", description="Run one elevator simulation.")
    parser.add_argument("--config", type=Path, required=True, help="configuration file (JSON)")
    parser.add_argument("--requests", type=Path, required=True, help="requests file (CSV)")
    parser.add_argument("--allocator", choices=[*ALLOCATORS, BOARD], default="nearest")
    parser.add_argument("--board", type=_board, metavar="usb:PORT or wifi:IP", help="where the ESP32 is, for --allocator esp32")
    parser.add_argument("--out", type=Path, default=Path("out/output.csv"), help="default: out/output.csv")
    parser.add_argument("--gui", action="store_true", help="show the run in a window")
    parser.add_argument("--speed", type=_speed, default=10, help="speed of the window, 1 to 1000 (default: 10)")
    args = parser.parse_args(argv)
    if (args.allocator == BOARD) != (args.board is not None):
        parser.error("--allocator esp32 and --board (usb:PORT or wifi:IP) go together")
    board = None
    try:
        config = load_config(args.config)
        requests = load_requests(args.requests, config)
        check_output(args.out, args.config, args.requests)
        if args.board:
            board = _connect(*args.board)
        simulation = Simulation(config, board or ALLOCATORS[args.allocator]())
        simulation.start(requests)
        if args.gui:
            _show(simulation, args.speed, args.allocator)
        simulation.advance(math.inf)  # without a window: the whole run; after it: what is left
        log = simulation.log
        log.write_csv(args.out)
        summary = summarize(args.out, args.requests)
    except (ValueError, OSError) as error:
        raise SystemExit(f"error: {error}") from None
    finally:
        if board:
            board.close()
    print(f"{len(requests)} requests, {len(log.rows)} rows written to {args.out}")
    print(format_summary(summary))
    print(f"mean allocate time: {simulation.mean_allocate_s * 1000:.3f} ms")
    print(f"longest allocate time: {simulation.max_allocate_s * 1000:.3f} ms")
    slow, calls = simulation.slow_allocate_calls, simulation.allocate_calls
    print(f"allocate calls above {ALLOCATE_LIMIT_S:g} s: {slow} of {calls}")
    if board:
        print(f"mean compute time on the board: {board.mean_compute_ms:.3f} ms")
        print(f"longest compute time on the board: {board.max_compute_ms:.3f} ms")


if __name__ == "__main__":
    main()

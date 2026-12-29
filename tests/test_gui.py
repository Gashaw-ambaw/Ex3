# Tests for the GUI: the Snapshot data (TC-39), the pace of the view (TC-48) and the window (TC-40).
# The drawing itself is checked by hand (TC-41).
import math
from pathlib import Path
from time import perf_counter

import pytest
from test_simulation import FakeAllocator, config_with

from elevator_sim.__main__ import main
from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.gui.pace import Pace
from elevator_sim.model.request import Request
from elevator_sim.sim.engine import Simulation
from elevator_sim.sim.snapshot import ElevatorSnapshot, Snapshot

ROOT = Path(__file__).resolve().parents[1]
FILES = ["--config", str(ROOT / "config/example.config.json"), "--requests", str(ROOT / "data/requests_sample.csv")]
HALF_TRIP = 5.7 + (7 / 0.8 + 0.8 / 0.3) / 2  # doors closed at 5.70, then half the time of a trip of 7 floors


def started(*requests, config=None, allocator=None):
    simulation = Simulation(config or config_with(0), allocator or NearestAllocator())
    simulation.start(list(requests))
    return simulation


@pytest.mark.parametrize(
    "until, expected",
    [
        pytest.param(1.0, ElevatorSnapshot("E1", 0, "opening", 0, (0, 7), (0,)), id="doors opening"),
        pytest.param(2.5, ElevatorSnapshot("E1", 0, "open", 1, (7,), ()), id="boarding"),
        pytest.param(HALF_TRIP, ElevatorSnapshot("E1", pytest.approx(3.5), "closed", 1, (7,), ()), id="between floors"),
        pytest.param(20.0, ElevatorSnapshot("E1", 7, "open", 0, (), ()), id="leaving"),
    ],
)
def test_snapshot(until, expected):
    """TC-39: one passenger, 0 to 7. The snapshot is at `until`, not at the last event."""
    simulation = started(Request("R1", 0.0, 0, 7))
    assert simulation.advance(until) is False
    assert simulation.snapshot() == Snapshot(until, (expected,))


def test_snapshot_moves_between_events():
    """TC-39: from 5.70 to 17.12 there is no event, and the position still grows in every frame."""
    simulation = started(Request("R1", 0.0, 0, 7))
    floors = []
    for until in range(6, 18):
        simulation.advance(until)
        floors.append(simulation.snapshot().elevators[0].floor)
    assert floors == sorted(set(floors))
    assert 0 < floors[0] < floors[-1] < 7


def test_snapshot_after_the_end():
    """The clock stops at the last event: the doors closed at 22.82."""
    simulation = started(Request("R1", 0.0, 0, 7))
    assert simulation.advance(1000.0) is True
    assert simulation.snapshot() == Snapshot(pytest.approx(22.82, abs=0.005), (ElevatorSnapshot("E1", 7, "closed", 0, (), ()),))


def test_snapshot_before_the_first_request():
    simulation = started(Request("R1", 50.0, 0, 7))
    assert simulation.advance(10.0) is False
    assert simulation.snapshot() == Snapshot(10.0, (ElevatorSnapshot("E1", 0, "closed", 0, (), ()),))


def test_pace_follows_the_speed():
    """TC-48: virtual seconds = real seconds x speed."""
    assert Pace(20).virtual_s(0.05) == pytest.approx(1.0)


def test_pace_caps_a_long_frame():
    """TC-48: a frozen or dragged window counts as 0.1 real seconds, so the view does not jump."""
    assert Pace(20).virtual_s(5.0) == pytest.approx(2.0)


def test_pace_pause():
    pace = Pace(20)
    pace.toggle_pause()
    assert pace.virtual_s(0.05) == 0
    pace.toggle_pause()
    assert pace.virtual_s(0.05) == pytest.approx(1.0)


def test_pace_limits():
    """TC-48: x2 and :2, never outside 1 to 1000."""
    pace = Pace(300)
    pace.faster()
    assert pace.speed == 600
    pace.faster()
    assert pace.speed == 1000
    pace = Pace(3)
    pace.slower()
    assert pace.speed == 1.5
    pace.slower()
    assert pace.speed == 1


@pytest.fixture
def tk():
    """The tkinter module, or skip when there is no tkinter or no display."""
    tkinter = pytest.importorskip("tkinter")
    try:
        tkinter.Tk().destroy()
    except tkinter.TclError as error:
        pytest.skip(f"no display: {error}")
    return tkinter


def test_window_opens(tk):
    """TC-40: open the window, draw some frames, use the keys, close it. Each key does what the help line says."""
    from elevator_sim.gui.window import Window

    simulation = started(Request("R1", 0.0, 0, 7), Request("R2", 1.0, 3, 5), config=config_with(0, 10))
    pace = Pace(10)
    window = Window(simulation, pace, "test")

    def press(key):
        window.root.focus_force()  # a key goes to the widget with the focus
        window.root.update()
        window.root.event_generate(key)
        window.root.update()

    try:
        press("<space>")
        assert pace.paused
        press("<space>")
        assert not pace.paused
        press("<Up>")
        assert pace.speed == 20
        press("<Down>")
        assert pace.speed == 10
    finally:
        window.root.destroy()


def test_window_follows_the_time(tk):
    """TC-40: each frame schedules the next one, so the run goes on without any key."""
    from elevator_sim.gui.window import Window

    simulation = started(Request("R1", 0.0, 0, 7))
    window = Window(simulation, Pace(10), "test")
    times = {simulation.time_s}
    deadline = perf_counter() + 5
    try:
        while len(times) < 4 and perf_counter() < deadline:
            window.root.update()
            times.add(simulation.time_s)
    finally:
        window.root.destroy()
    assert len(times) == 4


@pytest.mark.parametrize("options, speed", [(["--speed", "7"], 7), ([], 10)])
def test_speed_reaches_the_window(tmp_path, monkeypatch, options, speed):
    """TC-40: the window gets the value of --speed, or the default."""
    window = pytest.importorskip("elevator_sim.gui.window")
    speeds = []
    monkeypatch.setattr(window, "show", lambda simulation, speed, title: speeds.append(speed))
    main([*FILES, "--gui", *options, "--out", str(tmp_path / "output.csv")])
    assert speeds == [speed]


def test_close_in_the_middle(tk, tmp_path, monkeypatch):
    """TC-40: closing the window early does not cancel the run: the file equals a run without the GUI."""

    def close_early(root, n=0):
        root.update()
        root.destroy()

    monkeypatch.setattr(tk.Tk, "mainloop", close_early)
    main([*FILES, "--out", str(tmp_path / "plain.csv")])
    main([*FILES, "--gui", "--speed", "1", "--out", str(tmp_path / "gui.csv")])
    assert (tmp_path / "gui.csv").read_bytes() == (tmp_path / "plain.csv").read_bytes()


def test_error_during_the_run_closes_the_window(tk):
    """tkinter only prints an error of a callback and goes on. Ours must stop the program."""
    from elevator_sim.gui.window import show

    simulation = started(Request("R1", 0.0, 0, 7), allocator=FakeAllocator(None))
    with pytest.raises(ValueError, match="no Response"):
        show(simulation, 10, "test")


def test_run_is_start_and_advance():
    requests = [Request("R1", 0.0, 0, 7), Request("R2", 1.0, 3, 5)]
    simulation = started(*requests)
    assert simulation.advance(math.inf) is True
    assert simulation.log.rows == Simulation(config_with(0), NearestAllocator()).run(requests).rows

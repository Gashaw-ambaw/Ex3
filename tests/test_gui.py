# Tests for the GUI: the Snapshot data (TC-39), the pace of the view (TC-48) and the window (TC-40, TC-50).
# The drawing itself is checked by hand (TC-41).
import math
from pathlib import Path
from time import perf_counter

import pytest
from test_simulation import FakeAllocator, config_with

from elevator_sim.__main__ import main
from elevator_sim.allocation.nearest import NearestAllocator
from elevator_sim.gui.pace import Pace
from elevator_sim.model.request import Request, Response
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


class InTurn:
    """Gives the requests to E1, E2, E1.. in turn, `times` requests each time."""

    def __init__(self, times):
        self.times = times

    def init(self, config):
        self.ids = [spec.id for spec in config.elevators]
        self.count = 0

    def allocate(self, request, states):
        self.count += 1
        return Response(request.request_id, self.ids[(self.count - 1) // self.times % len(self.ids)])


@pytest.mark.parametrize(
    "elevators, passengers, texts, figures",
    [
        pytest.param(2, 1, ["E1", "E2"], 2, id="a figure for each"),
        pytest.param(2, 4, ["E1", "E2"], 8, id="the most figures"),
        pytest.param(2, 12, ["E1", "12", "E2", "12"], 2, id="a number instead"),
        pytest.param(4, 2, ["E1", "2", "E2", "2", "E3", "2", "E4", "2"], 0, id="many elevators, numbers only"),
    ],
)
def test_waiting_shows_the_elevator(tk, elevators, passengers, texts, figures):
    """TC-50: on each floor, the elevator that each waiting passenger was given to. All of it is inside the window."""
    from elevator_sim.gui.window import WAITING, Window

    requests = [Request(f"R{i:03}", 0.0, 5, 9) for i in range(elevators * passengers)]
    simulation = started(*requests, config=config_with(*[0] * elevators), allocator=InTurn(passengers))
    window = Window(simulation, Pace(1), "test")
    try:
        canvas, y = window.canvas, window._y(5) - window.row / 2
        items = [i for i in canvas.find_withtag("live") if canvas.bbox(i)[0] >= window.waiting_x - 2]  # bbox adds 1-2
        found = sorted((canvas.coords(i)[0], canvas.itemcget(i, "text")) for i in items if canvas.type(i) == "text"
                       and canvas.coords(i)[1] == y)
        assert [text for _, text in found] == texts
        heads = [i for i in items if canvas.type(i) == "oval" and canvas.itemcget(i, "fill") == WAITING]
        assert len(heads) == figures
        assert max(canvas.bbox(i)[2] for i in items) <= window.width
    finally:
        window.root.destroy()


@pytest.mark.parametrize("elevators", [1, 2])
@pytest.mark.parametrize("speed", [1000, 1.953125])
def test_header_fits(tk, elevators, speed):
    """TC-50: two windows with two elevators fit side by side on 1536 pixels, and nothing in the header is cut."""
    from elevator_sim.gui.window import HEADER_BAND, Window

    simulation = started(Request("R1", 0.0, 0, 7), config=config_with(*[0] * elevators))
    window = Window(simulation, Pace(speed), "insertion")
    try:
        assert window.width <= 750  # 1536 / 2, less the borders of the window
        window.canvas.delete("live")
        window._draw_header(simulation.snapshot(), finished=True)
        items = [i for i in window.canvas.find_withtag("live") if window.canvas.coords(i)[1] < HEADER_BAND]
        boxes = sorted(window.canvas.bbox(i) for i in items)
        assert len(boxes) == 4  # the allocator, the clock, "finished" and the speed
        assert boxes[0][0] >= 0 and boxes[-1][2] <= window.width
        assert all(left[2] < right[0] for left, right in zip(boxes, boxes[1:]))
    finally:
        window.root.destroy()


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

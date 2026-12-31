# Tests of the Link: the same run through a board, clean errors, the start of the board, and the command line (FR-15).
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fake_board import BoardProcess

from elevator_sim.__main__ import main
from elevator_sim.allocation.insertion import InsertionAllocator
from elevator_sim.comm import channel as channel_module
from elevator_sim.comm.link import Link, connect
from elevator_sim.formats.config_loader import load_config, load_requests
from elevator_sim.formats.generator import generate_requests
from elevator_sim.model.request import Request, Response
from elevator_sim.sim.engine import Simulation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "example.config.json"
SAMPLE = ROOT / "data" / "requests_sample.csv"
CONFIG = load_config(EXAMPLE)
REQUEST = Request("R1", 0.0, 0, 5)
READY = '@EX3 {"type": "ready"}'
ANSWER = '@EX3 {"type": "response", "response": {"request_id": "R1", "elevator_id": "E1"}, "compute_ms": 2.5}'


class ScriptedChannel:
    """A channel that answers each message with the lines of `script(message)`. An exception there is raised."""

    def __init__(self, script):
        self.script, self.lines, self.sent, self.closed = script, [], [], False

    def send(self, line):
        self.sent.append(line)
        if line:
            self.lines += self.script(json.loads(line))

    def receive(self, timeout_s):
        return self.lines.pop(0) if self.lines else None

    def close(self):
        self.closed = True


def one_answer(*lines):
    """A Link to a board that answers one request with these lines."""
    return Link(ScriptedChannel(lambda message: list(lines)), timeout_s=0.05)


# --- The same run through a board ---

def test_same_rows_as_insertion(tmp_path):
    """TC-43: the sample and evening 100, one after the other on the same board."""
    board = BoardProcess(tmp_path / "board")
    try:
        link = connect(lambda: board, timeout_s=20)
        for requests in (load_requests(SAMPLE, CONFIG), generate_requests(CONFIG, "evening", 100)):
            rows = Simulation(CONFIG, link).run(requests).rows
            assert rows == Simulation(CONFIG, InsertionAllocator()).run(requests).rows
        assert link.max_compute_ms > 0
    finally:
        board.stop()


# --- Messages and errors ---

def test_debug_lines_do_not_mix_with_the_answer(capsys):
    fake = '{"type": "response", "response": {"request_id": "R1", "elevator_id": "E2"}}'
    link = one_answer("before", "", "an unfinished line", fake, ANSWER, "after")
    assert link.allocate(REQUEST, []) == Response("R1", "E1")
    assert link.max_compute_ms == 2.5
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == ["board: before", "board: an unfinished line", f"board: {fake}"]


def test_mean_and_longest_compute_time():
    link = one_answer(ANSWER, ANSWER.replace("2.5", "7.5"))
    assert link.mean_compute_ms == 0.0
    link.allocate(REQUEST, [])
    link.allocate(REQUEST, [])
    assert (link.mean_compute_ms, link.max_compute_ms) == (5.0, 7.5)


def test_late_pong_is_skipped():
    """The PC may ask more than once if the board is ready, so one more pong can come after the start."""
    assert one_answer('@EX3 {"type": "pong", "token": "1"}', ANSWER).allocate(REQUEST, []) == Response("R1", "E1")


@pytest.mark.parametrize("lines, text", [
    (['@EX3 {"type": "error", "text": "MemoryError()"}'], r"MemoryError\(\)"),
    ([READY], "ready"),  # not the answer to this message
    (["@EX3 {broken"], "broken"),
    (["@EX3 []"], r"\[\]"),
    (['@EX3 {"type": "response"}'], "response"),
])
def test_bad_answer(lines, text):
    with pytest.raises(ValueError, match=text):
        one_answer(*lines).allocate(REQUEST, [])


def test_wrong_request_id_stops_the_run():
    def script(message):
        return [READY] if message["type"] == "init" else [ANSWER.replace("R1", "R9")]

    with pytest.raises(ValueError, match="request R1: the Response has request_id 'R9'"):
        Simulation(CONFIG, Link(ScriptedChannel(script), timeout_s=1)).run([REQUEST])


def test_no_answer():
    with pytest.raises(TimeoutError, match="no answer from the board in 0.05 s"):
        one_answer().allocate(REQUEST, [])


@pytest.mark.parametrize("method", ["send", "receive"])
def test_lost_connection(method):
    """The error says what happened, not only the text of the system."""
    link = one_answer(ANSWER)

    def unplugged(argument):
        raise OSError("WriteFile failed")

    setattr(link.channel, method, unplugged)
    with pytest.raises(ConnectionError, match="the connection to the board was lost: WriteFile failed"):
        link.allocate(REQUEST, [])


def test_endless_debug_lines_do_not_extend_the_wait(capsys):
    link = one_answer()
    link.channel.receive = lambda timeout_s: "still busy"
    with pytest.raises(TimeoutError, match="no answer"):
        link.allocate(REQUEST, [])


# --- The start of the board ---

def pong(message):
    """What a ready board answers while the PC waits for it."""
    assert message["type"] == "ping"
    return ['@EX3 {"type": "pong", "token": "%s"}' % message["token"]]


def test_connect_waits_until_the_board_has_started(monkeypatch):
    """The first two pings are lost, because the board is still starting. Nothing else is sent before the pong."""
    monkeypatch.setattr("elevator_sim.comm.link.PING_S", 0.01)
    pings = []

    def script(message):
        pings.append(message)
        return pong(message) if len(pings) == 3 else ["boot messages"]

    channel = ScriptedChannel(script)
    connect(lambda: channel, timeout_s=5)
    assert len(pings) == 3
    assert not channel.closed


def test_connect_drops_what_is_left_from_another_run():
    """A stopped run may leave half a line on the board, and an answer on the way. An old pong has another token."""
    old = ['@EX3 {"type": "error", "text": "half a line"}', READY, ANSWER, '@EX3 {"type": "pong", "token": "old"}']
    channel = ScriptedChannel(lambda message: old + pong(message) if message["type"] == "ping" else [ANSWER])
    link = connect(lambda: channel, timeout_s=5)
    assert channel.sent[0] == ""  # ends the half line, so the ping starts on a new one
    assert channel.lines == []
    assert link.allocate(REQUEST, []) == Response("R1", "E1")


def test_connect_opens_again_after_a_reset(monkeypatch):
    """The port is not there yet; then it opens, but the board resets and the port dies; then all is well."""
    monkeypatch.setattr("elevator_sim.comm.link.RETRY_S", 0.01)

    def reset(message):
        raise OSError("device disconnected")

    dying, good = ScriptedChannel(reset), ScriptedChannel(pong)
    results = [OSError("no such port"), dying, good]

    def open_channel():
        result = results.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    assert connect(open_channel, timeout_s=5).channel is good
    assert dying.closed


def test_connect_time_limit(monkeypatch):
    monkeypatch.setattr("elevator_sim.comm.link.PING_S", 0.01)
    silent = ScriptedChannel(lambda message: [])
    with pytest.raises(TimeoutError, match="not ready after 0.1 s: no answer"):
        connect(lambda: silent, timeout_s=0.1)
    assert silent.closed

    def no_port():
        raise OSError("no such port")

    with pytest.raises(TimeoutError, match="not ready after 0.1 s: no such port"):
        connect(no_port, timeout_s=0.1)


def busy(message):
    return ['@EX3 {"type": "busy", "token": "%s"}' % message["token"]] if message["type"] == "ping" else []


def test_connect_stops_at_once_if_the_board_is_busy():
    channel = ScriptedChannel(busy)
    with pytest.raises(ValueError, match="the board is busy with another run"):
        connect(lambda: channel, timeout_s=5)
    assert channel.closed


def test_connect_drops_an_old_busy():
    """It was the answer to another run."""
    channel = ScriptedChannel(lambda message: ['@EX3 {"type": "busy", "token": "old"}', *pong(message)])
    connect(lambda: channel, timeout_s=5)


def test_close_frees_the_board():
    """The empty line comes first, because a stopped run may leave half a line."""
    link = one_answer()
    link.close()
    assert link.channel.sent == ["", '{"type":"bye"}']
    assert link.channel.closed


# --- The command line ---

FILES = ["--config", str(EXAMPLE), "--requests", str(SAMPLE)]
ESP32 = ["--allocator", "esp32", "--board", "usb:COM99"]


def failing_board(fail_at):
    """A board that chooses E1 for each request, and is unplugged at request number `fail_at`."""
    count = 0

    def script(message):
        nonlocal count
        if message["type"] == "ping":
            return pong(message)
        if message["type"] == "init":
            return [READY]
        if message["type"] == "bye":
            return []
        count += 1
        if count == fail_at:
            raise OSError("device disconnected")
        return [ANSWER.replace("R1", message["request"]["request_id"])]

    return ScriptedChannel(script)


@pytest.fixture
def unplugged(monkeypatch):
    """The command line opens this channel in place of the USB port."""
    channel = failing_board(3)
    monkeypatch.setattr(channel_module, "UsbChannel", lambda port: channel)
    return channel


def check_failed_run(tmp_path, channel, options):
    """The run stops with a clear error and an exit code, and the files stay as they were."""
    old, new = tmp_path / "old.csv", tmp_path / "new.csv"
    old.write_text("old run", encoding="utf-8")
    out = old if "--gui" in options else new
    with pytest.raises(SystemExit) as stopped:
        main([*FILES, *ESP32, *options, "--out", str(out)])
    assert "the allocator failed" in stopped.value.code  # a text: Python prints it and exits with code 1
    assert "the connection to the board was lost: device disconnected" in stopped.value.code
    assert old.read_text(encoding="utf-8") == "old run"
    assert not new.exists()
    assert channel.closed


def test_board_fails_in_the_middle(tmp_path, unplugged):
    check_failed_run(tmp_path, unplugged, [])


def test_board_fails_with_the_window_open(tmp_path, unplugged, monkeypatch, capsys):
    """The error happens inside a tkinter callback. The window must close by itself, and the program must stop."""
    tkinter = pytest.importorskip("tkinter")
    try:
        tkinter.Tk().destroy()
    except tkinter.TclError as error:
        pytest.skip(f"no display: {error}")
    stuck, loops, real_mainloop = [], [], tkinter.Tk.mainloop

    def mainloop(root, n=0):
        loops.append(root)
        sent = [line for line in unplugged.sent if "allocate" in line]
        assert len(sent) < 3  # the failure is still ahead, so it happens in a callback
        root.after(15000, lambda: (stuck.append(True), root.destroy()))  # a test must not hang
        real_mainloop(root, n)

    monkeypatch.setattr(tkinter.Tk, "mainloop", mainloop)
    check_failed_run(tmp_path, unplugged, ["--gui", "--speed", "1000"])
    assert len(loops) == 1 and not stuck
    with pytest.raises(tkinter.TclError):
        loops[0].winfo_exists()  # the window is gone
    assert "Exception in Tkinter callback" not in capsys.readouterr().err


def test_board_run_writes_the_file(tmp_path, monkeypatch, capsys):
    channel = failing_board(None)
    ports = []
    monkeypatch.setattr(channel_module, "UsbChannel", lambda port: ports.append(port) or channel)
    main([*FILES, *ESP32, "--out", str(tmp_path / "output.csv")])
    assert (tmp_path / "output.csv").exists()
    assert ports == ["COM99"]
    assert channel.closed
    printed = capsys.readouterr().out
    assert "mean compute time on the board: 2.500 ms" in printed
    assert "longest compute time on the board: 2.500 ms" in printed


@pytest.mark.parametrize("options, text", [
    (["--allocator", "esp32"], "--board"),
    (["--allocator", "insertion", "--board", "usb:COM99"], "--board"),
    (["--allocator", "esp32", "--board", "COM99"], "usb:"),
    (["--allocator", "esp32", "--board", "usb:"], "usb:"),
    (["--allocator", "esp32", "--board", "wifi:"], "wifi:"),
    (["--allocator", "esp32", "--board", "ble:1"], "wifi:"),
])
def test_bad_options(options, text, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(channel_module, "UsbChannel", lambda port: pytest.fail("the port was opened"))
    with pytest.raises(SystemExit):
        main([*FILES, *options, "--out", str(tmp_path / "output.csv")])
    assert text in capsys.readouterr().err
    assert not (tmp_path / "output.csv").exists()


def test_serial_is_not_imported_without_the_board(tmp_path):
    """A new process, because other tests may import it."""
    code = (
        "import sys; from elevator_sim.__main__ import main; main(sys.argv[1:]); "
        "sys.exit('serial was imported' if 'serial' in sys.modules else 0)"
    )
    env = os.environ | {"PYTHONPATH": str(ROOT / "src")}
    args = [*FILES, "--out", str(tmp_path / "output.csv")]
    done = subprocess.run([sys.executable, "-c", code, *args], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr

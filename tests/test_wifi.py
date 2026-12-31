# Tests of WiFi without a board and without a network: the PC channel, the board's TCP server, one run at a time, secrets.
import importlib.util
import json
import socket
import sys
import time
from types import SimpleNamespace

import pytest
from fake_board import FIRMWARE, NAME, NOT_FOUND, PASSWORD, WRONG_PASSWORD, BoardProcess, load_install, wifi_board
from test_link import CONFIG, FILES, REQUEST, SAMPLE, ScriptedChannel

from elevator_sim.__main__ import main
from elevator_sim.allocation.insertion import InsertionAllocator
from elevator_sim.comm import channel as channel_module
from elevator_sim.comm.channel import WifiChannel
from elevator_sim.comm.link import connect
from elevator_sim.formats.config_loader import load_requests
from elevator_sim.formats.generator import generate_requests
from elevator_sim.formats.messages import to_message
from elevator_sim.model.elevator import ElevatorState
from elevator_sim.sim.engine import Simulation

EVENING = generate_requests(CONFIG, "evening", 100)
STATES = [ElevatorState(spec.id, 0.0, spec.initial_floor, (), 0) for spec in CONFIG.elevators]
BUSY = "the board is busy with another run"


@pytest.fixture
def board(tmp_path, monkeypatch):
    """Time runs faster: the PC shows every 0.1 s that it is there, and the board waits 1 s for it."""
    monkeypatch.setattr(channel_module, "BEAT_S", 0.1)
    board = wifi_board(tmp_path / "board")
    try:
        wait_until_listening(board)
        yield board
    finally:
        board.stop()


def wait_until_listening(board, wait_s=10):
    """The board needs a moment to start its TCP server. Before that, a connection is refused."""
    end = time.monotonic() + wait_s
    while True:
        try:
            socket.create_connection(("127.0.0.1", board.port), 1).close()
            return
        except OSError:
            assert time.monotonic() < end, "the board does not listen"
            time.sleep(0.02)


def usb_link(board):
    return connect(lambda: board, timeout_s=20)


def wifi_link(board):
    return connect(board.wifi, timeout_s=20)


def when_free(board, link, wait_s=10):
    """A new run as soon as the board is free: `bye` over WiFi and `ping` over USB come to two threads."""
    end = time.monotonic() + wait_s
    while True:
        try:
            return link(board)
        except ValueError:
            assert time.monotonic() < end, "still busy"


def expected_rows(requests):
    return Simulation(CONFIG, InsertionAllocator()).run(requests).rows


def wifi_state(board):
    """The board's answer about its WiFi, asked over USB."""
    board.send('{"type":"wifi"}')
    while True:
        line = board.receive(20)
        assert line is not None, "no answer"
        if line.startswith("@EX3 "):
            message = json.loads(line.removeprefix("@EX3 "))
            if message["type"] == "wifi":
                return message


def wait_for_state(board, text):
    end = time.monotonic() + 10
    while text not in (message := wifi_state(board))["state"]:
        assert time.monotonic() < end, message
        time.sleep(0.02)
    return message


# --- The PC channel ---

@pytest.fixture
def pair():
    """A WifiChannel and the other side of its connection."""
    with socket.create_server(("127.0.0.1", 0)) as server:
        channel = WifiChannel("127.0.0.1", server.getsockname()[1])
        other = server.accept()[0]
        yield channel, other
        channel.close()
        other.close()


def test_lines_in_pieces(pair):
    channel, other = pair
    other.sendall(b"one\r\ntwo\nhal")
    assert [channel.receive(5), channel.receive(5), channel.receive(0.05)] == ["one", "two", None]
    other.sendall(b"f\n\xff\n")
    assert channel.receive(5) == "half"
    assert channel.receive(5) is not None  # bad bytes do not stop the reading
    channel.send("ping")
    assert other.recv(100) == b"ping\n"


def test_no_delay(pair):
    assert pair[0]._socket.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)


def test_beat(monkeypatch):
    """Empty lines by themselves, never inside a message, and not after close."""
    monkeypatch.setattr(channel_module, "BEAT_S", 0.001)
    with socket.create_server(("127.0.0.1", 0)) as server:
        channel = WifiChannel("127.0.0.1", server.getsockname()[1])
        with server.accept()[0] as other, other.makefile("r") as lines:
            for _ in range(200):
                channel.send("x" * 500)
            time.sleep(0.05)
            channel.close()
            received = lines.read().split("\n")
    assert set(received) == {"", "x" * 500}
    assert received.count("x" * 500) == 200 and received.count("") > 3


def test_closed_by_the_board(pair):
    channel, other = pair
    other.close()
    with pytest.raises(OSError, match="closed the connection"):
        channel.receive(5)


def test_nobody_listens():
    with socket.socket() as unused:
        unused.bind(("127.0.0.1", 0))
        with pytest.raises(OSError):
            WifiChannel("127.0.0.1", unused.getsockname()[1])


# --- The same run over WiFi ---

def test_same_rows_as_insertion(board):
    """TC-43 over WiFi: two runs, one after the other. Each run frees the board."""
    for requests in (load_requests(SAMPLE, CONFIG), EVENING):
        link = wifi_link(board)
        assert Simulation(CONFIG, link).run(requests).rows == expected_rows(requests)
        link.close()


def test_command_line(board, tmp_path, monkeypatch):
    addresses, real = [], WifiChannel
    monkeypatch.setattr(channel_module, "WifiChannel", lambda ip: addresses.append(ip) or real("127.0.0.1", board.port))
    wait_for_state(board, "connected")
    files = {}
    for name, options in (("wifi", ["esp32", "--board", "wifi:192.0.2.7"]), ("pc", ["insertion"])):
        main([*FILES, "--allocator", *options, "--out", str(tmp_path / f"{name}.csv")])
        files[name] = (tmp_path / f"{name}.csv").read_bytes()
    assert files["wifi"] == files["pc"]
    assert addresses == ["192.0.2.7"]


# --- One run at a time ---

@pytest.mark.parametrize("first, second", [(usb_link, wifi_link), (wifi_link, usb_link), (wifi_link, wifi_link)])
def test_second_run_is_busy(board, first, second):
    """The second run stops at once, and the first run ends as usual. Then the board is free."""
    wait_for_state(board, "connected")
    link = first(board)
    simulation = Simulation(CONFIG, link)
    simulation.start(EVENING)
    simulation.advance(EVENING[50].time_s)
    started = time.monotonic()
    with pytest.raises(ValueError, match=BUSY):
        second(board)
    assert time.monotonic() - started < 5
    simulation.advance(float("inf"))
    assert simulation.log.rows == expected_rows(EVENING)
    link.close()
    when_free(board, second).init(CONFIG)


def test_other_messages_do_not_touch_the_run(board):
    """A connection that does not ask first, and one that only asks for the state."""
    link = wifi_link(board)
    link.init(CONFIG)
    stranger = board.wifi()
    stranger.send(json.dumps({"type": "init", "config": {}}))
    stranger.send('{"type":"bye"}')
    stranger.send("not json \xff")
    assert wifi_state(board)["state"] == "connected"
    stranger.close()
    assert link.allocate(REQUEST, STATES).request_id == "R1"


@pytest.mark.parametrize("bad", [b"\xff\xfe\n", b'{"type": "ping", "token": "\xff"}\n'])
@pytest.mark.parametrize("kind", ["usb", "wifi"])
def test_bad_bytes_get_an_error(board, kind, bad):
    """Bytes that are not UTF-8, in the middle of a run: an error, and the same run goes on."""
    channel = board if kind == "usb" else board.wifi()
    send_bytes = board.send_bytes if kind == "usb" else channel._socket.sendall

    def answer():
        while (line := channel.receive(10)) is not None:
            if line.startswith("@EX3 "):
                return json.loads(line.removeprefix("@EX3 "))["type"]

    channel.send(json.dumps({"type": "init", "config": to_message(CONFIG)}))
    assert answer() == "ready"
    send_bytes(bad)
    assert answer() == "error"
    channel.send(json.dumps({"type": "allocate", "states": [to_message(s) for s in STATES], "request": to_message(REQUEST)}))
    assert answer() == "response"


def test_endless_line_ends_only_its_own_connection(board):
    """It must not fill the memory of the board, because then the run would stop too."""
    link = wifi_link(board)
    link.init(CONFIG)
    with socket.create_connection(("127.0.0.1", board.port), 5) as stranger:
        with pytest.raises(OSError):
            for _ in range(50):  # it goes on sending, so it is not closed for silence
                stranger.sendall(b"x" * 2000)  # no end of line
                time.sleep(0.1)
    assert link.allocate(REQUEST, STATES).request_id == "R1"


def test_paused_run_keeps_the_board(board):
    """A pause of 3 times the board's limit for silence: still busy for others, and the run goes on."""
    link = wifi_link(board)
    simulation = Simulation(CONFIG, link)
    simulation.start(EVENING)
    simulation.advance(EVENING[50].time_s)
    time.sleep(3)
    with pytest.raises(ValueError, match=BUSY):
        usb_link(board)
    simulation.advance(float("inf"))
    assert simulation.log.rows == expected_rows(EVENING)


def test_dropped_connection_frees_the_board(board):
    link = wifi_link(board)
    link.init(CONFIG)
    link.channel.close()  # no bye, like a program that was killed
    when_free(board, usb_link, 0.8).init(CONFIG)  # sooner than the limit for silence


def test_silent_connection_frees_the_board(board):
    """The PC is gone without closing the connection, for example its WiFi went off."""
    wait_for_state(board, "connected")
    with socket.create_connection(("127.0.0.1", board.port)) as gone:
        gone.sendall(b'{"type":"ping","token":"1"}\n')
        assert b"pong" in gone.recv(100)
        with pytest.raises(ValueError, match=BUSY):
            usb_link(board)
        when_free(board, usb_link).init(CONFIG)


def test_lost_network(board):
    """The run stops with a clear error, USB is free at once, and WiFi works again when the network is back."""
    link = wifi_link(board)
    link.init(CONFIG)
    board.network_down()
    wait_for_state(board, "not found")
    with pytest.raises(ConnectionError, match="the connection to the board was lost"):
        for _ in range(3):  # the first message may still leave the PC
            link.allocate(REQUEST, STATES)
    usb = when_free(board, usb_link)
    assert Simulation(CONFIG, usb).run(EVENING).rows == expected_rows(EVENING)
    usb.close()
    board.network_up()
    when_free(board, wifi_link).init(CONFIG)


# --- USB without WiFi, the state, and secrets ---

@pytest.mark.parametrize("file, down, text", [
    (None, None, "no wifi.json"),
    ("{broken " + PASSWORD, None, "not valid"),
    (json.dumps({"ssid": NAME, "pass": PASSWORD}), None, "not valid"),
    (json.dumps({"ssid": NAME, "password": PASSWORD}), NOT_FOUND, "not found"),
    (json.dumps({"ssid": NAME, "password": PASSWORD}), WRONG_PASSWORD, "wrong password"),
    (json.dumps({"ssid": NAME, "password": PASSWORD}), 203, "203"),
    (json.dumps({"ssid": NAME, "password": PASSWORD}), None, "connected"),
])
def test_usb_works_and_no_secret_gets_out(tmp_path, capsys, file, down, text):
    board = BoardProcess(tmp_path / "board", file, down)
    try:
        message = wait_for_state(board, text)
        assert message.keys() == {"type", "state", "ip"}
        assert message["ip"] == ("127.0.0.1" if text == "connected" else None)
        load_install().show_ip(lambda: board, wait_s=1)
        link = usb_link(board)
        requests = load_requests(SAMPLE, CONFIG)
        assert Simulation(CONFIG, link).run(requests).rows == expected_rows(requests)
        printed = capsys.readouterr()
        everything = "".join(board.seen) + printed.out + printed.err
        assert (message["ip"] or text) in printed.out
        assert NAME not in everything and PASSWORD not in everything
    finally:
        board.stop()


def test_show_ip_waits_for_the_board_to_start(capsys):
    """Right after an install the port is not there yet, and then the first question is lost."""
    questions = []

    def script(message):
        questions.append(message)
        return ['@EX3 {"type": "wifi", "state": "connected", "ip": "192.0.2.7"}'] if len(questions) == 2 else []

    channel = ScriptedChannel(script)
    problems = [OSError("no such port")]

    def open_channel():
        if problems:
            raise problems.pop()
        return channel

    install = load_install()
    install.ASK_S = 0.05
    install.show_ip(open_channel, wait_s=5)
    assert capsys.readouterr().out == "the board's IP address: 192.0.2.7\n"
    assert channel.closed


def test_show_ip_without_an_answer():
    install = load_install()
    install.ASK_S = 0.05
    with pytest.raises(SystemExit, match="no answer from the board"):
        install.show_ip(lambda: ScriptedChannel(lambda message: []), wait_s=0.2)


def test_broken_new_connection_ends_only_itself(monkeypatch):
    """The other side may be gone before the board sets the options. Then `_accept` must not raise."""
    class Gone:
        closed = False

        def setsockopt(self, *option):
            raise OSError("not connected")

        def close(self):
            self.closed = True

    monkeypatch.setitem(sys.modules, "network", SimpleNamespace())
    spec = importlib.util.spec_from_file_location("board_wifi", FIRMWARE / "wifi.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    gone, clients = Gone(), []
    module.Wifi()._accept(SimpleNamespace(accept=lambda: (gone, None)), clients)
    assert clients == [] and gone.closed


@pytest.mark.parametrize("text", [
    "{broken " + PASSWORD, "[]", json.dumps({"ssid": NAME}), json.dumps({"ssid": NAME, "password": 12345678}),
    "\ufeff" + json.dumps({"ssid": NAME, "password": PASSWORD}),
])
def test_bad_wifi_file_is_not_copied(tmp_path, text):
    file = tmp_path / "wifi.json"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit) as stopped:
        load_install().check_wifi_file(file)
    assert "wifi.json" in stopped.value.code
    assert NAME not in stopped.value.code and PASSWORD not in stopped.value.code


def test_good_wifi_file(tmp_path):
    file = tmp_path / "wifi.json"
    file.write_text(json.dumps({"ssid": NAME, "password": PASSWORD}), encoding="utf-8")
    load_install().check_wifi_file(file)


def test_password_file_is_not_in_git():
    assert "local/" in (FIRMWARE.parents[1] / ".gitignore").read_text(encoding="utf-8").splitlines()

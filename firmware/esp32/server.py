"""The board's side of the link: one JSON line in, one JSON line out, with Insertion behind it (FR-15).

It also runs in normal Python, so the tests use it without a board.
"""
import _thread
import json
import sys
import time

from elevator_sim.allocation.insertion import InsertionAllocator
from elevator_sim.model.building import SimulationConfig
from elevator_sim.model.elevator import ElevatorState
from elevator_sim.model.request import Request

MARK = "@EX3 "  # a message starts with it; the PC treats any other line as a debug print
USB = "usb"  # the name of the USB client; a WiFi client is its socket


class Server:
    """Answers all connections, one run at a time. The first client that asks owns the board until it leaves."""

    def __init__(self, wifi_status):
        """`wifi_status` gives the state of the WiFi as a dict, without the network's name and password."""
        self.wifi_status = wifi_status
        self.allocator = None
        self.owner = None
        self.lock = _thread.allocate_lock()  # USB and WiFi are in two threads

    def answer(self, line, client):
        """The text to send back for one line, or None if there is no answer."""
        with self.lock:
            message = self._handle(line, client)
        # The first new line ends a debug print that did not end its own line
        return message and "\n" + MARK + json.dumps(message) + "\n"

    def release(self, client):
        """This client left. If the run was its own, the board is free."""
        with self.lock:
            self._release(client)

    def _release(self, client):
        if self.owner is client:
            self.owner = self.allocator = None

    def _handle(self, line, client):
        """Any problem becomes an `error` message, and the server goes on."""
        try:
            message = json.loads(line)
            kind = message["type"]
            if kind == "wifi":
                status = self.wifi_status()
                return {"type": "wifi", "state": status["state"], "ip": status["ip"]}
            if kind == "bye":
                self._release(client)
                return None
            if self.owner is None:
                self.owner = client
            if self.owner is not client:
                return {"type": "busy", "token": message.get("token")}
            if kind == "ping":
                return {"type": "pong", "token": message["token"]}
            if kind == "init":
                self.allocator = None  # if this init fails, the old run must not go on
                allocator = InsertionAllocator()
                allocator.init(SimulationConfig(**message["config"]))
                self.allocator = allocator
                return {"type": "ready"}
            if kind == "allocate":
                return self._allocate(message)
            raise ValueError("unknown message type " + repr(kind))
        except Exception as error:
            return {"type": "error", "text": repr(error)}

    def _allocate(self, message):
        """Run the algorithm for one request, and measure only its computing time."""
        if self.allocator is None:
            raise ValueError("allocate before init")
        request = Request(**message["request"])
        states = [ElevatorState(**state) for state in message["states"]]
        started = time.time_ns()
        response = self.allocator.allocate(request, states)
        compute_ms = (time.time_ns() - started) / 1000000
        answer = {"request_id": response.request_id, "elevator_id": response.elevator_id}
        return {"type": "response", "response": answer, "compute_ms": compute_ms}


def serve(server):
    """Answer lines from the standard input until it closes. On the board this is the USB port.

    It reads bytes, as WiFi does: sys.stdin.readline() raises an error here if they are not UTF-8, and the board stops.
    """
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return
        if line.strip():
            answer = server.answer(line, USB)
            if answer:
                sys.stdout.write(answer)

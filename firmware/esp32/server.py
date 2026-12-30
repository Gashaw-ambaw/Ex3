"""The board's side of the link: one JSON line in, one JSON line out, with Insertion behind it (FR-15).

It also runs in normal Python, so the tests use it without a board.
"""
import json
import sys
import time

from elevator_sim.allocation.insertion import InsertionAllocator
from elevator_sim.model.building import SimulationConfig
from elevator_sim.model.elevator import ElevatorState
from elevator_sim.model.request import Request

MARK = "@EX3 "  # a message starts with it; the PC treats any other line as a debug print


class Server:
    """Answers the messages of one PC. A new `init` starts a new run."""

    def __init__(self):
        self.allocator = None

    def handle(self, line):
        """The answer to one line. Any problem becomes an `error` message, and the server goes on."""
        try:
            message = json.loads(line)
            kind = message["type"]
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


def serve():
    """Answer lines from the standard input until it closes. On the board this is the USB port."""
    server = Server()
    while True:
        line = sys.stdin.readline()
        if not line:
            return
        if line.strip():
            # The first new line ends a debug print that did not end its own line
            sys.stdout.write("\n" + MARK + json.dumps(server.handle(line)) + "\n")

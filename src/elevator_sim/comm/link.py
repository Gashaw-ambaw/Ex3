"""Link (CMP-07): looks like an allocator to the Simulator, and sends each call to the board as a JSON line (D9, D23).

A message from the board starts with "@EX3 ". Any other line is a debug print, shown on stderr.
"""
from __future__ import annotations

import json
import sys
from time import monotonic, sleep, time_ns

from ..formats.messages import to_message
from ..model.building import SimulationConfig
from ..model.elevator import ElevatorState
from ..model.request import Request, Response

MARK = "@EX3 "
START_S = 10  # the longest wait for the board to be ready
ANSWER_S = 10  # the longest wait for one answer
PING_S = 0.5  # how long to wait for a pong before the next ping
RETRY_S = 0.5  # how long to wait before opening the port again


class Link:
    """The allocator on the board. It has init and allocate, with no base class (D12)."""

    def __init__(self, channel, timeout_s: float = ANSWER_S) -> None:
        """Use a channel to a board that is ready (see `connect`)."""
        self.channel = channel
        self.timeout_s = timeout_s
        self.max_compute_ms = 0.0  # the longest computing time on the board, without the link
        self.mean_compute_ms = 0.0  # the mean of all answers so far
        self._answers = 0

    def init(self, config: SimulationConfig) -> None:
        """Start a new run on the board."""
        self._ask({"type": "init", "config": to_message(config)}, "ready")

    def allocate(self, request: Request, states: list[ElevatorState]) -> Response:
        """Let the board choose an elevator. The Simulator checks the Response."""
        states = [to_message(state) for state in states]
        answer = self._ask({"type": "allocate", "states": states, "request": to_message(request)}, "response")
        try:
            response = Response(**answer["response"])
            self.max_compute_ms = max(self.max_compute_ms, answer["compute_ms"])
        except (KeyError, TypeError):
            raise ValueError(f"bad answer from the board: {answer}") from None
        self._answers += 1
        self.mean_compute_ms += (answer["compute_ms"] - self.mean_compute_ms) / self._answers
        return response

    def close(self) -> None:
        """Tell the board that the run has ended, and close the channel."""
        _close(self.channel)

    def _ask(self, message: dict, expected: str) -> dict:
        """Send one message and return the answer, which must be of the type `expected`."""
        try:
            answer = self._exchange(json.dumps(message, separators=(",", ":")))
        except OSError as error:
            raise ConnectionError(f"the connection to the board was lost: {error}") from error
        if answer is None:
            raise TimeoutError(f"no answer from the board in {self.timeout_s:g} s")
        if answer.get("type") != expected:
            raise ValueError(f"bad answer from the board: {answer}")
        return answer

    def _exchange(self, line: str) -> dict | None:
        """Send a line and return the answer, or None if it does not arrive in time."""
        self.channel.send(line)
        end = monotonic() + self.timeout_s
        while (left_s := end - monotonic()) > 0:
            text = _receive(self.channel, left_s)
            if text is not None:
                answer = _parse(text)
                if answer.get("type") != "pong":  # a late pong: `connect` may ask more than once
                    return answer
        return None


def connect(open_channel, timeout_s: float = START_S) -> Link:
    """Open the channel and wait until the board is ready: it answers a ping with the same token.

    Opening the port may reset the board, and after plugging in it needs time to start. So the ping is repeated,
    and the port is opened again if it fails. Whatever comes before the pong is left from another run.
    A board that is busy with another run raises ValueError at once.
    """
    ping = {"type": "ping", "token": str(time_ns())}
    end = monotonic() + timeout_s
    problem = "no answer"
    while True:
        channel = None
        try:
            channel = open_channel()
            while (left_s := end - monotonic()) > 0:
                channel.send("")  # ends half a line of a run that was stopped
                channel.send(json.dumps(ping))
                if _wait_for_pong(channel, ping["token"], min(PING_S, left_s)):
                    return Link(channel)
        except OSError as error:
            problem = error
        except BaseException:  # busy, or Ctrl+C
            _close(channel)
            raise
        _close(channel)
        left_s = end - monotonic()
        if left_s <= 0:
            raise TimeoutError(f"the board is not ready after {timeout_s:g} s: {problem}")
        sleep(min(RETRY_S, left_s))


def _close(channel) -> None:
    """Free the board for the next run and close the channel, if there is one. The connection may be lost already."""
    if channel is None:
        return
    try:
        channel.send("")  # ends half a line of a run that was stopped
        channel.send('{"type":"bye"}')
    except OSError:
        pass
    finally:
        channel.close()


def _wait_for_pong(channel, token: str, timeout_s: float) -> bool:
    """True if the pong with this token arrives in time. Messages with no token or another one are dropped."""
    end = monotonic() + timeout_s
    while (left_s := end - monotonic()) > 0:
        text = _receive(channel, left_s)
        if text is not None:
            try:
                answer = _parse(text)
            except ValueError:  # cut in the middle, from another run
                continue
            if answer.get("token") == token:
                if answer.get("type") == "busy":
                    raise ValueError("the board is busy with another run; try again when it has ended")
                if answer.get("type") == "pong":
                    return True
    return False


def _receive(channel, timeout_s: float) -> str | None:
    """The text of the next message, or None if the next line is not a message or nothing arrived."""
    line = channel.receive(timeout_s)
    if line is not None and line.startswith(MARK):
        return line[len(MARK):]
    if line:
        print(f"board: {line}", file=sys.stderr)
    return None


def _parse(text: str) -> dict:
    """The message as a dict."""
    try:
        message = json.loads(text)
    except ValueError:
        message = None
    if not isinstance(message, dict):
        raise ValueError(f"bad answer from the board: {text}")
    return message

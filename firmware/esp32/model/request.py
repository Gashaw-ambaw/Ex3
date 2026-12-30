"""Board version of model/request.py: plain classes, because MicroPython has no dataclasses.

The parameters equal the fields of the PC classes; a test compares them.
"""


class Request:
    """One passenger call: at `time_s`, from floor `src` to floor `dst`."""

    def __init__(self, request_id, time_s, src, dst):
        self.request_id = request_id
        self.time_s = time_s
        self.src = src
        self.dst = dst


class Response:
    """Allocator answer: which elevator serves the request."""

    def __init__(self, request_id, elevator_id):
        self.request_id = request_id
        self.elevator_id = elevator_id

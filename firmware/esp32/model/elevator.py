"""Board version of model/elevator.py: plain classes, because MicroPython has no dataclasses.

The parameters equal the fields of the PC classes; a test compares them. Built directly from the JSON dicts.
"""


class BoardingTime:
    """Boarding time of one passenger: normal distribution with a lower limit."""

    def __init__(self, mean, std, min):
        self.mean = mean
        self.std = std
        self.min = min


class ElevatorSpec:
    """Static elevator specification. Never changes during a run."""

    def __init__(
        self, id, floors, initial_floor, max_weight_kg, max_persons, door_open_s, door_close_s,
        max_speed_floors_per_s, acceleration_floors_per_s2, boarding_time_s,
    ):
        self.id = id
        self.floors = tuple(floors)
        self.initial_floor = initial_floor
        self.max_weight_kg = max_weight_kg
        self.max_persons = max_persons
        self.door_open_s = door_open_s
        self.door_close_s = door_close_s
        self.max_speed_floors_per_s = max_speed_floors_per_s
        self.acceleration_floors_per_s2 = acceleration_floors_per_s2
        self.boarding_time_s = BoardingTime(**boarding_time_s)

    def stops_at(self, floor):
        """True if this elevator stops at the given floor."""
        return floor in self.floors


class ElevatorState:
    """Dynamic state report, sent to the allocator."""

    def __init__(self, elevator_id, time_s, floor, queue=(), persons=None, load_kg=None):
        self.elevator_id = elevator_id
        self.time_s = time_s
        self.floor = floor
        self.queue = tuple(queue)
        self.persons = persons
        self.load_kg = load_kg

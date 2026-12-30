"""Board version of model/building.py: plain classes, because MicroPython has no dataclasses.

The parameters equal the fields of the PC classes; a test compares them. Built directly from the JSON dicts.
"""
from .elevator import ElevatorSpec


class Building:
    """Building definition: floors and its elevators. The metadata stays a dict: the allocator does not use it."""

    def __init__(self, name, floors, elevators, address=None, metadata=None):
        self.name = name
        self.floors = tuple(floors)
        self.elevators = tuple(ElevatorSpec(**elevator) for elevator in elevators)
        self.address = address
        self.metadata = metadata


class SimulationConfig:
    """Root of the configuration, sent once before the first request."""

    def __init__(self, seed, building):
        self.seed = seed
        self.building = Building(**building)

    @property
    def elevators(self):
        """The elevators, in configuration order."""
        return self.building.elevators

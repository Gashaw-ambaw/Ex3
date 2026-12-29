"""The window: a 2D side view of the building, drawn from the Simulator's snapshot (FR-14, D10).

Only this file imports tkinter, and it is imported only with --gui.
"""
from __future__ import annotations

import tkinter
from collections import Counter
from time import perf_counter

from ..sim.engine import Simulation
from ..sim.snapshot import ElevatorSnapshot
from .pace import Pace

FRAME_MS = 33  # about 30 frames per second
HEADER, FOOTER, MARGIN = 70, 60, 12  # pixels
LABELS_W, ELEVATOR_W, WAITING_W, SHAFT_W = 60, 170, 90, 44
MAX_ROW, SCREEN_RESERVE = 28, 130  # reserve: the title bar and the taskbar
FONT = ("Segoe UI", 10)
DOOR_GAP = {"closed": 0.0, "opening": 0.5, "open": 0.85}  # the open part of the cabin width
KEYS = "Space: pause     Up / Down: speed x2 / :2"
LEGEND = "red dot: next stops     dark grey: floor not served"


class Window:
    """One window that follows one run."""

    def __init__(self, simulation: Simulation, pace: Pace, title: str) -> None:
        """Open the window and schedule the first frame. The simulation must be started."""
        self.simulation = simulation
        self.pace = pace
        self.title = title
        self.error: Exception | None = None
        building = simulation.config.building
        self.floors = building.floors
        rows = self.floors[-1] - self.floors[0] + 1

        self.root = tkinter.Tk()
        self.root.title(f"Elevator simulation - {title}")
        self.root.resizable(False, False)
        space = self.root.winfo_screenheight() - SCREEN_RESERVE - HEADER - FOOTER
        self.row = max(4, min(MAX_ROW, space // rows))
        self.bottom = HEADER + rows * self.row
        self.waiting_x = LABELS_W + ELEVATOR_W * len(building.elevators) + WAITING_W // 2
        self.width = self.waiting_x + WAITING_W // 2
        self.canvas = tkinter.Canvas(
            self.root, width=self.width, height=self.bottom + FOOTER, background="white", highlightthickness=0
        )
        self.canvas.pack()
        self._draw_building()

        self.root.bind("<space>", lambda event: pace.toggle_pause())
        self.root.bind("<Up>", lambda event: pace.faster())
        self.root.bind("<Down>", lambda event: pace.slower())
        self.root.focus_force()
        self._last_frame = perf_counter()
        self._frame()

    def _frame(self) -> None:
        """Advance the run by the time since the last frame, draw it, and schedule the next frame."""
        now = perf_counter()
        try:
            finished = self.simulation.advance(self.simulation.time_s + self.pace.virtual_s(now - self._last_frame))
            self._draw(finished)
        except Exception as error:  # tkinter would only print it and go on; `show` raises it
            self.error = error
            self.root.destroy()
            return
        self._last_frame = now
        if not finished:
            self.root.after(FRAME_MS, self._frame)

    def _y(self, floor: float) -> float:
        """The bottom line of a floor. The lowest floor is at the bottom."""
        return self.bottom - (floor - self.floors[0]) * self.row

    def _shaft_x(self, index: int) -> int:
        """The left side of a shaft."""
        return LABELS_W + ELEVATOR_W * index + 30

    def _text(self, x: float, y: float, text: str, **options) -> None:
        self.canvas.create_text(x, y, text=text, **({"font": FONT, "fill": "black"} | options))

    def _draw_building(self) -> None:
        """What never changes: floors, shafts, names and the help lines."""
        every = -(-14 // self.row)  # with many floors the rows are low, and only some get a number
        for floor in self.floors:
            y = self._y(floor)
            self.canvas.create_line(LABELS_W, y, self.width - MARGIN, y, fill="#dddddd")
            if floor % every == 0:
                self._text(LABELS_W - 12, y - self.row / 2, str(floor), anchor="e")
        for index, spec in enumerate(self.simulation.config.elevators):
            x = self._shaft_x(index)
            self._text(x + SHAFT_W / 2, HEADER - 12, spec.id)
            for floor in self.floors:
                color = "#f4f4f4" if spec.stops_at(floor) else "#b0b0b0"
                y = self._y(floor)
                self.canvas.create_rectangle(x, y - self.row, x + SHAFT_W, y, fill=color, outline="#dddddd")
        self._text(LABELS_W - 12, HEADER - 12, "floor", anchor="e")
        self._text(self.waiting_x, HEADER - 12, "waiting")
        self._text(MARGIN, self.bottom + 18, KEYS, anchor="w", fill="#555555")
        self._text(MARGIN, self.bottom + 40, LEGEND, anchor="w", fill="#555555")

    def _draw(self, finished: bool) -> None:
        """What changes: the clock, the elevators and the waiting passengers."""
        self.canvas.delete("live")
        snapshot = self.simulation.snapshot()
        minutes, seconds = divmod(int(snapshot.time_s), 60)
        status = "FINISHED" if finished else "PAUSED" if self.pace.paused else ""
        header = f"t = {minutes // 60:02}:{minutes % 60:02}:{seconds:02}     x{self.pace.speed:g}     {self.title}"
        self._text(MARGIN, 22, header, anchor="w", tags="live", font=(*FONT, "bold"))
        self._text(self.width - MARGIN, 22, status, anchor="e", tags="live", font=(*FONT, "bold"), fill="#c0392b")
        for index, elevator in enumerate(snapshot.elevators):
            self._draw_elevator(index, elevator)
        waiting = Counter(floor for elevator in snapshot.elevators for floor in elevator.waiting)
        for floor, count in waiting.items():
            self._text(self.waiting_x, self._y(floor) - self.row / 2, str(count), tags="live")

    def _draw_elevator(self, index: int, elevator: ElevatorSnapshot) -> None:
        """The next stops, the cabin with its doors, and the number of passengers."""
        x, middle = self._shaft_x(index), self._shaft_x(index) + SHAFT_W / 2
        for floor in elevator.queue:
            y = self._y(floor) - self.row / 2
            self.canvas.create_oval(middle - 4, y - 4, middle + 4, y + 4, fill="#c0392b", outline="", tags="live")
        bottom = self._y(elevator.floor)
        top, left, right = bottom - self.row + 1, x + 2, x + SHAFT_W - 2
        self.canvas.create_rectangle(left, top, right, bottom, fill="#ffe9a8", outline="#1f4e79", tags="live")
        door = (right - left) / 2 * (1 - DOOR_GAP[elevator.doors])
        for x0, x1 in ((left, left + door), (right - door, right)):
            self.canvas.create_rectangle(x0, top, x1, bottom, fill="#5b8db8", outline="#1f4e79", tags="live")
        places = self.simulation.config.elevators[index].max_persons
        self._text(right + 10, (top + bottom) / 2, f"{elevator.persons}/{places}", anchor="w", tags="live")


def show(simulation: Simulation, speed: float, title: str) -> None:
    """Show a started run until the user closes the window. The run may not be finished then."""
    try:
        window = Window(simulation, Pace(speed), title)
    except tkinter.TclError as error:
        raise OSError(f"cannot open a window: {error}") from None
    if window.error is None:
        window.root.mainloop()
    if window.error is not None:
        raise window.error

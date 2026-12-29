"""The window: a 2D side view of the building, drawn from the Simulator's snapshot (FR-14, D10).

Only this file imports tkinter, and it is imported only with --gui.
"""
from __future__ import annotations

import tkinter
from collections import Counter
from time import perf_counter
from tkinter.font import Font

from ..sim.engine import Simulation
from ..sim.snapshot import ElevatorSnapshot, Snapshot
from .pace import Pace

FRAME_MS = 33  # about 30 frames per second
# Sizes in pixels, also of the text, so the layout is the same on every screen scale
HEADER, HEADER_BAND, FOOTER, MARGIN = 104, 62, 44, 16
LABELS_W, ELEVATOR_W, SHAFT_W = 58, 215, 112
MIN_W = 640  # the header needs it, also with one elevator
MAX_ROW, SCREEN_RESERVE = 28, 130  # reserve: the title bar and the taskbar
MAX_FIGURES, FIGURE_W = 4, 17  # more waiting passengers than this: one figure and a number
FONT = "Segoe UI"
DOOR_GAP = {"closed": 0.0, "opening": 0.66, "open": 0.9}  # the open part of the cabin width; the count fits in it
KEYS = "Space: pause    Up / Down: speed x2 / :2"

# Blue (elevators) and orange (waiting) were checked together for color-blind viewers and for 3:1 contrast on white
ELEVATOR, WAITING = "#2370cd", "#d9540f"
WHITE, INK, GREY_INK = "#ffffff", "#191919", "#666666"
PANEL_INK, EARTH = "#c9d3de", "#ddd6ca"  # quiet text in the header; the ground around the basement
BAND, SHAFT, GRID = "#1f2d3d", "#dfe7f1", "#dedede"
NO_STOP, HATCH, WALL = "#d2d2d2", "#8a8a8a", "#8a97a8"  # a floor the elevator passes without a stop; the shaft's walls
BASEMENT, BUILDING = "#eeeeee", "#555555"
HATCH_STEP = 10  # pixels between the diagonal lines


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
        self.text_size = max(8, min(22, self.row - 4))  # of the numbers inside a row
        self.bottom = HEADER + rows * self.row
        self.waiting_x = LABELS_W + ELEVATOR_W * len(building.elevators)
        # "Waiting" has a part for each elevator: its name, then figures. With many elevators: its name and a number
        self.max_figures = MAX_FIGURES if len(building.elevators) <= 3 else 0
        name = Font(self.root, family=FONT, size=-17, weight="bold")
        self.name_w = max(name.measure(spec.id) for spec in building.elevators) + 6
        self.group_w = self.name_w + max(self.max_figures, 2) * FIGURE_W + 14
        self.width = max(MIN_W, self.waiting_x + self.group_w * len(building.elevators) + MARGIN)
        self.canvas = tkinter.Canvas(
            self.root, width=self.width, height=self.bottom + FOOTER, background=WHITE, highlightthickness=0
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
        return LABELS_W + ELEVATOR_W * index + 20

    def _text(self, x: float, y: float, text: str, size: int, *, bold: bool = False, **options) -> int:
        """Text of `size` pixels (tkinter reads a negative size as pixels). Returns its canvas id."""
        font = (FONT, -size, "bold" if bold else "normal")
        return self.canvas.create_text(x, y, text=text, font=font, **({"fill": INK} | options))

    def _stop(self, x: float, y: float, **options) -> None:
        """The mark of a planned stop."""
        self.canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill=ELEVATOR, outline="", **options)

    def _hatched(self, left: float, top: float, right: float, bottom: float) -> None:
        """A light gray area with thin diagonal lines. The lines continue from one floor to the next."""
        self.canvas.create_rectangle(left, top, right, bottom, fill=NO_STOP, outline="")
        first = -(-int(left + top) // HATCH_STEP) * HATCH_STEP
        for total in range(first, int(right + bottom), HATCH_STEP):  # on each line, x + y = total
            x0, x1 = max(left, total - bottom), min(right, total - top)
            self.canvas.create_line(x0, total - x0, x1, total - x1, fill=HATCH)

    def _draw_building(self) -> None:
        """What never changes: the building, the floors, the shafts, the names and the help line."""
        self.canvas.create_rectangle(0, 0, self.width, HEADER_BAND, fill=BAND, outline="")
        names_y = (HEADER_BAND + HEADER) / 2
        right = self.width - MARGIN
        ground = self._y(min(max(0, self.floors[0]), self.floors[-1] + 1))  # with no basement: the building's bottom
        if ground < self.bottom:
            self.canvas.create_rectangle(0, ground, self.width, self.bottom + 8, fill=EARTH, outline="")
        self.canvas.create_rectangle(LABELS_W, ground, right, self.bottom, fill=BASEMENT, outline="")
        every = -(-17 // self.row)  # with many floors the rows are low, and only some get a number
        for floor in self.floors:
            y = self._y(floor)
            self.canvas.create_line(LABELS_W, y, right, y, fill=GRID)
            if floor % every == 0:
                self._text(LABELS_W - 14, y - self.row / 2, str(floor), 17, bold=floor == 0, anchor="e", fill=INK)
        self.canvas.create_rectangle(LABELS_W, HEADER, right, self.bottom, outline=BUILDING, width=2)
        self.canvas.create_line(0, ground, self.width, ground, fill=BUILDING, width=5)
        for index, spec in enumerate(self.simulation.config.elevators):
            self._draw_shaft(self._shaft_x(index), [floor for floor in self.floors if spec.stops_at(floor)])
            self._text(self._shaft_x(index) + SHAFT_W / 2, names_y, spec.id, 20, bold=True)
        self._text(LABELS_W - 14, names_y, "Floor", 15, anchor="e", fill=GREY_INK)
        self._text(self.waiting_x, names_y, "Waiting", 20, bold=True, anchor="w")

        y = self.bottom + FOOTER / 2 + 4
        self._stop(MARGIN + 6, y)
        self._text(MARGIN + 18, y, "next stop", 14, anchor="w", fill=GREY_INK)
        self._hatched(MARGIN + 94, y - 9, MARGIN + 122, y + 9)
        self._text(MARGIN + 130, y, "no stop on this floor", 14, anchor="w", fill=GREY_INK)
        self._text(self.width - MARGIN, y, KEYS, 14, anchor="e", fill=GREY_INK)

    def _draw_shaft(self, x: int, served: list[int]) -> None:
        """One column from the lowest served floor to the highest, with the floors between them that have no stop."""
        for floor in range(served[0], served[-1] + 1):
            y = self._y(floor)
            if floor in served:
                self.canvas.create_rectangle(x, y - self.row, x + SHAFT_W, y, fill=SHAFT, outline=WHITE)
            else:
                self._hatched(x, y - self.row, x + SHAFT_W, y)
        top, bottom = self._y(served[-1]) - self.row, self._y(served[0])
        self.canvas.create_rectangle(x, top, x + SHAFT_W, bottom, outline=WALL, width=2)

    def _draw(self, finished: bool) -> None:
        """What changes: the header, the elevators and the waiting passengers."""
        self.canvas.delete("live")
        snapshot = self.simulation.snapshot()
        self._draw_header(snapshot, finished)
        for index, elevator in enumerate(snapshot.elevators):
            self._draw_elevator(index, elevator)
            for floor, count in Counter(elevator.waiting).items():
                x = self.waiting_x + index * self.group_w
                self._draw_waiting(x, self._y(floor) - self.row / 2, elevator.elevator_id, count)

    def _draw_header(self, snapshot: Snapshot, finished: bool) -> None:
        """The allocator, the virtual time, the speed, and whether the view is paused or finished."""
        minutes, seconds = divmod(int(snapshot.time_s), 60)
        clock = f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}"
        status = "finished" if finished else "paused" if self.pace.paused else ""
        y = HEADER_BAND / 2
        self._text(MARGIN, y, self.title.capitalize(), 32, bold=True, anchor="w", fill=WHITE, tags="live")
        self._text(self.width / 2, y, clock, 36, bold=True, fill=WHITE, tags="live")
        speed = self._text(
            self.width - MARGIN, y, f"x{self.pace.speed:g}", 32, bold=True, anchor="e", fill=WHITE, tags="live"
        )
        self._text(self.canvas.bbox(speed)[0] - 10, y + 2, status, 20, anchor="e", fill=PANEL_INK, tags="live")

    def _draw_elevator(self, index: int, elevator: ElevatorSnapshot) -> None:
        """The next stops, and the cabin: its doors, the number of passengers, and a word while it is not closed."""
        left, right = self._shaft_x(index), self._shaft_x(index) + SHAFT_W
        middle = (left + right) / 2
        for floor in elevator.queue:
            self._stop(middle, self._y(floor) - self.row / 2, tags="live")
        bottom = self._y(elevator.floor) - 1
        top = bottom - self.row + 2
        self.canvas.create_rectangle(left, top, right, bottom, fill=WHITE, outline=ELEVATOR, width=2, tags="live")
        door = SHAFT_W / 2 * (1 - DOOR_GAP[elevator.doors])
        for x0, x1 in ((left, left + door), (right - door, right)):
            self.canvas.create_rectangle(x0, top, x1, bottom, fill=ELEVATOR, outline=ELEVATOR, tags="live")
        closed = elevator.doors == "closed"
        count = f"{elevator.persons}/{self.simulation.config.elevators[index].max_persons}"
        y = (top + bottom) / 2
        self._text(middle, y, count, self.text_size, bold=True, fill=WHITE if closed else INK, tags="live")
        if not closed:
            self._text(right + 10, y, elevator.doors, 17, anchor="w", tags="live")

    def _draw_waiting(self, x: float, y: float, elevator_id: str, count: int) -> None:
        """Who waits on a floor for one elevator: its name, and a figure for each passenger, or a number if many."""
        self._text(x, y, elevator_id, min(17, self.text_size), bold=True, anchor="w", fill=ELEVATOR, tags="live")
        x += self.name_w
        figures = count if count <= self.max_figures else min(1, self.max_figures)
        for i in range(figures):
            self._draw_figure(x + FIGURE_W * (i + 0.5), y)
        if count > self.max_figures:
            self._text(x + FIGURE_W * figures + 4, y, str(count), self.text_size, bold=True, anchor="w", tags="live")

    def _draw_figure(self, x: float, y: float) -> None:
        """One waiting passenger: a head and shoulders."""
        size = min(20, self.row - 5)
        head, top = size * 0.4, y - size / 2
        self.canvas.create_oval(x - head / 2, top, x + head / 2, top + head, fill=WAITING, outline="", tags="live")
        side, neck, foot = round(size * 0.36), top + head + 2, y + size / 2
        left_half = (x - side, foot, x - side, neck + 4, x - side + 4, neck)
        right_half = (x + side - 4, neck, x + side, neck + 4, x + side, foot)
        self.canvas.create_polygon(left_half + right_half, fill=WAITING, outline="", tags="live")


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

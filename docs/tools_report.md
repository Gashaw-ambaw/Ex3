# Tools Report

Short survey of existing tools and libraries, so we build only the glue. Every claim needs a source; mark anything unchecked "not verified". Status: DRAFT (P4).

## 1. Needs
Elevator simulation clock, request generation, GUI, JSON validation, PC–ESP32 link, tests.

## 2. Existing elevator simulators
Not reused: the lecturer asked for our own definition and not to copy an existing GitHub elevator project (key points section 6). Papers and a patent for the allocation idea are listed in `edd.md` section 3 (abstracts only, not verified in full). The course repo has only a README about folders (checked 21/12).

## 3. Python libraries
| Need | Tool | Decision | Note |
|---|---|---|---|
| Tests | `pytest` | Use | In `pyproject.toml`, version not pinned |
| Schema check | `jsonschema` (Draft 2020-12) | Use | Already used in `tests/test_smoke.py` |
| Event list | `heapq` (standard library) | Use | A simple loop; no library needed |
| Random numbers | `random` (standard library) | Use | Seeded per passenger (`edd.md` section 5) |
| GUI | `tkinter` (standard library) | Use | Canvas is enough for a 2D side view. On macOS a Homebrew Python may need the `python-tk` package: **not verified**, check in P7.8 |
| Simulation library | SimPy | Rejected | Not needed for a loop with `heapq`; one more dependency. Not verified here |
| GUI | pygame, matplotlib animation | Rejected | Outside the standard library; no gain for a 2D view |

## 4. ESP32 toolchain
Only after the lecturer's guidance (D1). Assumption, **not verified**: MicroPython on the board, with the allocator in plain Python and no outside libraries; the alternative is C++ (Arduino). Details of MicroPython are general knowledge, not from the course. BLE, WiFi or USB: open (`srs.md` Q-5).

## 5. Selection criteria
Works on Windows and macOS, simple, maintained, small.

## 6. Decisions
`pytest`, `jsonschema`, `heapq`, `random`, `tkinter`. These are implementation choices and stay in `edd.md` section 1; they do not go to `decisions.md`.

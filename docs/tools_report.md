# Tools Report

Short survey of existing tools and libraries, so we build only the glue. Every claim needs a source; mark anything unchecked "not verified". Status: final (31/12/2026).

## 1. Needs
Elevator simulation clock, request generation, GUI, JSON validation, PC–ESP32 link, tests.

## 2. Existing elevator simulators
Not reused: the lecturer asked for our own definition and not to copy an existing GitHub elevator project (key points section 6). Papers and a patent for the allocation idea are listed in `edd.md` section 3 (abstracts only, not verified in full). The class repo has one student's project and no shared benchmark set (checked 31/12, `sow.md` section 6); no code was taken from it.

## 3. Python libraries
| Need | Tool | Decision | Note |
|---|---|---|---|
| Tests | `pytest` | Use | In `pyproject.toml`, version not pinned |
| Schema check | `jsonschema` (Draft 2020-12) | Use | Already used in `tests/test_smoke.py` |
| Event list | `heapq` (standard library) | Not used | The loop takes the earliest next event of a few elevators (D13); a heap would keep old events after a change of target |
| Random numbers | `random` (standard library) | Use | Seeded per passenger (`edd.md` section 5) |
| GUI | `tkinter` (standard library) | Use | Canvas is enough for a 2D side view. On macOS a Homebrew Python may need the `python-tk` package: **not verified**. The CI passes on macOS, but it is not checked whether the window tests ran there |
| CI | GitHub Actions | Use | Runs `pytest` on Windows and macOS (NFR-03). Free standard runners for public repos ([docs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)); private repos: cost not verified |
| Property tests | `hypothesis` | Rejected | One parametrized test over 20 seeds is enough. Not verified |
| Coverage | `pytest-cov` | Rejected | Exit criteria use requirement coverage (`stp.md` section 4). Not verified |
| Import rules | `import-linter` | Rejected | An `ast` test checks the few rules (TC-26). Not verified |
| Simulation library | SimPy | Rejected | Not needed for a simple loop; one more dependency. Not verified here |
| GUI | pygame, matplotlib animation | Rejected | Outside the standard library; no gain for a 2D view |

## 4. ESP32 toolchain
Used on an ESP32-S3-Zero (D23, checked on the board 30/12):

| Need | Tool | Note |
|---|---|---|
| Language on the board | MicroPython v1.29.0 | Runs the files of `allocation/` unchanged. C++ is not needed |
| Install MicroPython | `esptool` 5.7.0 | Once for each board |
| Copy the files | `mpremote` 1.29.0 | Called by `firmware/esp32/install.py` |
| USB link | `pyserial` 3.5 | Needed only for a run over USB |
| WiFi link | `socket` (standard library) | On the board also MicroPython's `network`. BLE is not used |

**Checked 29/12:** the [MicroPython library list](https://docs.micropython.org/en/latest/library/index.html) has `heapq`, `json`, `math` and `collections`, but not `dataclasses` or `typing`. Absence from the list does not prove they cannot be installed (micropython-lib, not checked). `model` uses `dataclasses`, so the board has its own small version of `model`.

## 5. Selection criteria
Works on Windows and macOS, simple, maintained, small.

## 6. Decisions
`pytest`, `jsonschema`, `random`, `tkinter`. These are implementation choices and stay in `edd.md` section 1; they do not go to `decisions.md`.

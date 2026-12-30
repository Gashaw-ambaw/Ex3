# Software Test Plan (STP)

How we test and when we are done. Status: DRAFT (P6). IDs: `FR-xx`, `NFR-xx`, `Q-n` in `srs.md`; `AC-n` in `sow.md`; `CMP-nn` in `sdd.md`; `D1`.. in `decisions.md`; `TC-nn` in `std.md`. "contract n" means section n of `docs/contract/CONTRACT.md`.

## 1. Scope
- **Tested:** CMP-01 to CMP-07 and the contract messages (`srs.md` section 8 maps each requirement to its tests).
- **CMP-07 and FR-15 (ESP32)** are tested in two ways: automatic tests without a board, and runs on the real board by hand (section 2).

## 2. Test levels
All levels run with `pytest`, and `jsonschema` checks the schema. No other test tool (rejected ones: `tools_report.md`).

| Level | What it tests |
|---|---|
| Unit | Pure functions (`travel_time`, `stop_time`, `boarding_time`), the stop-order rule, `Elevator.add`, Metrics, the two allocators, an `ast` check of the imports of `allocation/` |
| Contract | The schema, the 8 rules of contract 13, JSON round trip of every message, `requests.csv` format |
| Scenario | A full run of the Simulator and of the Generator, and the checks on `output.csv` |
| GUI | Automatic: the Snapshot data, and a smoke test that opens the window and skips when there is no display. Manual: a 3-line checklist for the drawing |
| ESP | Automatic: the real board files run in a second process, with USB as a pipe and WiFi as TCP inside the computer; only `machine` and `network` are fake. By hand, on the real board: the same output, a second run, a lost network, a paused run |

- **Lecture levels** (lecture 2a, Docs, slide 18): unit = Unit; integration and system = Contract and Scenario; acceptance = AC-1 to AC-7 (`std.md` section 3). The lectures do not define a format; this is our choice.
- **Property test:** one test, `@pytest.mark.parametrize` over 20 seeds (our choice, not a measurement). For each passenger ASSIGN <= PICKUP <= DROPOFF; the load never exceeds `max_persons`; two runs give the same sum of times.
- **Reference scenarios** (S1 by hand, with an assert; S2 and S3 generated, measured in P8): `std.md` section 4 and D15.
- **NFR-02:** a test checks that the Simulator measures and prints the longest `allocate` time. There is no assert on 0.5 s: it is the lecturer's example. Times on the ESP32: `results.md`. The value is logged in P8 and compared by hand (`api.md` section 5).
- **CI** is not a level. It runs the same tests on another system (section 3).

## 3. Environment
- Python 3.11 or newer (`pyproject.toml`). The developer or Claude Code runs the tests on Windows, and the CI runs them on Windows and macOS.
- **CI (NFR-03):** GitHub Actions runs `pytest` on Windows and on macOS (`.github/workflows/test.yml`). The repo is public, and the standard runners are free for public repos ([GitHub docs](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)). If the repo becomes private, this decision is checked again (the macOS cost for private repos is not verified). It has passed on both systems (NFR-03, **MEASURED**: `std.md` section 2).
- **MEASURED** is a number from a run, written with date, command and system. **ESTIMATE** is any number without a run (0.5 s, the speed range, the number of tests before `std.md` is complete).
- The result of each run is added to the run log in `std.md` section 2.

## 4. Entry and exit criteria
**Entry**
- The documents passed `doc-reviewer`.
- In every code step the test is written before the code, and at the start of the step all earlier tests are green.

**Exit**
1. Every FR and NFR has at least one test that ran and passed. The open question Q-2 has no tests.
2. AC-1 to AC-7 are linked to tests in `std.md` section 3, and all pass.
3. No open "important" finding from `/code-review`.

The measure is requirement coverage. There is no code-coverage tool, so there is no code-coverage number (a number without a source is not added).

## 5. Test cases and results
Test cases, the run log and the reference scenarios: `std.md`.

## 6. Risks
1. **The CI has no board.** The runs on the real board are by hand, and were done only from Windows.
2. **macOS is tested only through the CI.** It is not checked whether the window tests run there or are skipped.
3. **The GUI drawing is checked by hand.** The automatic tests check the data and that the window opens.
4. **The open question Q-2 has no tests yet.**
5. **Insertion may not beat Nearest** in the generated scenarios S2 and S3. That is a result to report in `results.md`, not a failure (D15).
6. **`tkinter` on macOS** may need a separate install (`tools_report.md`, not verified). Where there is no display the smoke test skips, so the CI may not prove the window.

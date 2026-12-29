# Software Test Description (STD)

The exact tests: steps, expected results and actual results. The strategy is in `stp.md`. Status: DRAFT (P6). IDs: `FR-xx`, `NFR-xx`, `Q-n` in `srs.md`; `AC-n` in `sow.md`; `D1`.. in `decisions.md`. "contract n" means section n of `docs/contract/CONTRACT.md`. The number of tests is an **ESTIMATE** until the code is written.

## 1. Test cases
"Verifies" lists FR, NFR or C5 only; FR to use case to component is in `srs.md` section 8. Automation is a proposed pytest file and test name; the final names are set in P7. Actual results are in section 2, not here. "Pre" is "none" unless written.

| TC | Title | Verifies | Level | Pre | Steps and input | Expected | Automation |
|---|---|---|---|---|---|---|---|
| TC-01 | Package imports | none (smoke test) | Unit | none | Import every package of `elevator_sim` | No error | `test_smoke.py::test_package_imports` |
| TC-02 | Example config matches the schema | FR-01 | Contract | none | Validate `config/example.config.json` against the schema | Valid | `test_smoke.py::test_example_config_matches_schema` |
| TC-03 | Requests sample header | FR-02 | Contract | none | Read the first line of `data/requests_sample.csv` | `request_id,time_s,src,dst` | `test_smoke.py::test_requests_sample_header` |
| TC-04 | Schema break is rejected | FR-01 | Contract | none | Load a config with a missing key, a wrong type, and an extra key | Rejected. The error names the file and the key | `test_loader.py::test_schema_errors` |
| TC-05 | Rules 1-5 and 7 of contract 13 | FR-01 | Contract | none | One config per rule: repeated elevator id; elevator floor outside the building; `initial_floor` not in the elevator floors; range with max < min; boarding min > mean; `lobby_floor` outside the building | Each is rejected. The error names the rule | `test_loader.py::test_config_rules` (parametrize) |
| TC-06 | Rule 6: `src = dst` | FR-02 | Contract | none | A request file with `src = dst` | Rejected. The error names file, line and rule | `test_loader.py::test_request_src_equals_dst` |
| TC-07 | Rule 6: no elevator serves the pair | FR-02 | Contract | none | A request whose `src` and `dst` have no common elevator | Rejected, with file, line and rule | `test_loader.py::test_request_no_elevator` |
| TC-08 | Requests: unknown floor | FR-02 | Contract | none | A request with a floor outside the building | Rejected, with file, line and rule | `test_loader.py::test_request_unknown_floor` |
| TC-09 | Requests: bad number or empty field | FR-02 | Contract | none | A row with a text time, a negative time, or a missing field | Rejected, with file and line | `test_loader.py::test_request_bad_row` |
| TC-10 | Requests: valid file loads | FR-02 | Contract | none | Load `data/requests_sample.csv` | Rows are returned in time order | `test_loader.py::test_load_requests_ok` |
| TC-11 | Requests: equal times | FR-02 | Contract | none | Two rows with the same time and ids `R10`, `R2` | Sorted by `request_id` in string order. Depends on Q-6 | `test_loader.py::test_equal_times_order` |
| TC-12 | Invalid Response stops the run | FR-08 | Scenario | none | A fake allocator answers: an elevator that does not stop at `src` and `dst` (rule 8); another `request_id`; an exception | The run stops. The error names the request | `test_simulation.py::test_invalid_response` (parametrize) |
| TC-13 | File with a bad row is not run | FR-02 | Contract | none | A file with one good row and one row that breaks contract 11 | Rejected. Nothing is simulated | `test_loader.py::test_bad_file_not_run` |
| TC-14 | Message round trip | NFR-04 | Contract | none | Send MSG-01 to MSG-04 through JSON and back; check each against the schema | Equal to the original, and valid | `test_messages.py::test_json_round_trip` |
| TC-15 | Contract 12 example, full run | FR-05, FR-12 | Scenario | Copy of the example config with `std = 0` | Run the example request (call at 3.10, E1, floor 0 to 7) | DROPOFF is `approx(22.22, abs=0.005)` (exact 22.2167, from the contract 12 example) | `test_simulation.py::test_contract_example` |
| TC-16 | `travel_time` | FR-05 | Unit | none | Distance 7 with `v` 0.8 and `a` 0.3 (contract 12 example); a short distance (never reaches `v`); distance 0 | 11.42 (by hand, from contract 12); `2*sqrt(d/a)`; 0 | `test_motion.py::test_travel_time` |
| TC-17 | `stop_time` | FR-05 | Unit | none | Leaving and boarding counts 0, 1 and 2, with `boarding = mean` | `door_open_s + (leaving + boarding) * boarding_time + door_close_s`. By hand, one boarding with the values of contract 12 (2.0, 1.2, 2.5): 5.7 | `test_motion.py::test_stop_time` |
| TC-18 | `boarding_time` | FR-06 | Unit | none | Same seed and `request_id` twice; other order of calls; `std = 0`; a draw below `min` | Same value; no change with the order; equals `mean`; at least `min` | `test_boarding.py::test_boarding_time` |
| TC-19 | Stop-order rule (`plan_stops`) | FR-16 | Unit | none | Idle elevator; passenger in the direction; passenger against it; two passengers with one floor; elevator that skips floors (E2 of the example) | `[src, dst]`; pass 1; pass 2; no repeated floor in a pass; only floors it stops at | `test_stop_order.py::test_plan_stops` (parametrize) |
| TC-20 | Two copies of the rule agree (D14) | FR-16, NFR-04 | Unit | none | Give both copies the same riders, waiting passengers, position, direction and `blocked` | The same stops | `test_stop_order.py::test_copies_agree` |
| TC-21 | Nearest | FR-10 | Unit | none | Nearest floor; a tie; the nearest is expected full; all expected full | The nearest; first in the config; the next one; one is chosen anyway (D4) | `test_allocators.py::test_nearest` |
| TC-22 | Insertion | FR-11 | Unit | none | Smallest increase of the sum; a tie; an elevator that cannot serve the pair; all expected full | The smallest; first in the config; never chosen; one is chosen anyway | `test_allocators.py::test_insertion` |
| TC-23 | Allocator estimate matches the simulation | FR-11 | Scenario | none | One elevator, `std = 0`, all calls at time 0, 50 seeds, 1 to 3 places: compare the allocator's estimated sum with the simulated sum | Equal, tolerance 1e-6 s, also with full elevators (D20) | `test_allocators.py::test_estimate_close` |
| TC-24 | Metrics | FR-13 | Unit | none | A hand-built `output.csv` | Sum, mean wait, mean ride, mean and maximum total, maximum wait, retries and passengers of each elevator are equal to the hand values | `test_metrics.py::test_summarize` |
| TC-25 | Metrics groups a repeated request | FR-13, FR-17 | Unit | none | Rows of `R5` and `R5-2`, and a `requests.csv` with `R5` only | Counted as one passenger, from the first ASSIGN to the last DROPOFF. Depends on Q-1 | `test_metrics.py::test_repeated_request` |
| TC-26 | Allocator uses only the contract | NFR-04, C5 | Unit | none | `ast` check of every file in `allocation/`. (a) Imports: only `model` and the standard library; `random`, `os`, `socket` and the project packages `sim`, `gui`, `formats` and `comm` are forbidden. (b) No call to `open`. Source of the bans: `sdd.md`, CMP-04 row ("Must not") | No forbidden import and no `open` call | `test_architecture.py::test_allocation_imports`, `::test_no_open` |
| TC-27 | Full run on the sample file | FR-12, FR-05 | Scenario | none | Run `data/requests_sample.csv` | Each row of `output.csv` is checked against `OutputCsvRow` in the schema, and each request has ASSIGN, PICKUP and DROPOFF | `test_simulation.py::test_sample_run` |
| TC-28 | Message order | FR-07, FR-09 | Scenario | none | A spy allocator records the calls | No request before its time; before each Request, one state per elevator in config order; equal times by `request_id`. Depends on Q-6 | `test_simulation.py::test_message_order` |
| TC-29 | Elevator arrives full | FR-17 | Scenario | One elevator at floor 0, `max_persons = 1`, other values as TC-44 | (a) R1 and R2 at t = 0, both from 0 to 5. (b) R1 at t = 0 from 0 to 9; R2 at t = 1 from 5 to 9 | (a) The rows of section 5: R2 has only ASSIGN; no `R2-3`; the second PICKUP is after the first DROPOFF; the sum is 62.47. (b) The doors open at 5 with nobody leaving: R2 has only ASSIGN; `R2-2` ASSIGN 16.62, PICKUP 42.15, DROPOFF 55.52; R1 PICKUP 2.00, DROPOFF 28.78; `abs=0.005`. Depends on Q-1 | `test_simulation.py::test_full_elevator` (parametrize) |
| TC-30 | Edge cases | FR-12 | Scenario | none | One request; an empty file; two requests at the same time; negative floors; `std = 0` | Each run ends with a valid `output.csv` (empty file: header only) | `test_simulation.py::test_edge_cases` (parametrize) |
| TC-31 | Property test, 20 seeds (our choice) | FR-05, FR-11, NFR-01 | Scenario | none | For seeds 0 to 19: generate, run both allocators | ASSIGN <= PICKUP <= DROPOFF for every passenger; load <= `max_persons`; two runs give the same sum | `test_properties.py::test_properties` (parametrize) |
| TC-32 | Repeatable files | NFR-01 | Scenario | none | Run twice with the same inputs; generate twice with the same inputs | `output.csv` is equal byte by byte; `requests.csv` is equal byte by byte | `test_determinism.py::test_same_bytes` |
| TC-33 | S1 against the golden file | NFR-01, FR-05 | Scenario | S1 | Run S1 with Nearest | Equal to `expected_output.csv`, compared by lines (`encoding="utf-8"`) | `test_scenarios.py::test_s1_golden` |
| TC-34 | S1: Insertion is not worse | FR-11 | Scenario | S1 | Run S1 with both allocators | Sum of Insertion <= sum of Nearest (D15) | `test_scenarios.py::test_s1_insertion` |
| TC-35 | Generator | FR-03 | Scenario | none | For `morning`, `lunch`, `evening` and `day`: N requests; a bad config | The file has N rows and passes the Loader; a bad config writes no file | `test_generator.py::test_generator` (parametrize) |
| TC-36 | Longest `allocate` time is printed | NFR-02 | Scenario | none | Run the sample file | The summary shows the longest `allocate` time. No assert on 0.5 s (value logged in P8) | `test_simulation.py::test_allocate_time_printed` |
| TC-37 | Speed does not change the output | NFR-05, FR-04 | Scenario | no GUI | Run with `--speed 1` and with `--speed 1000` | `output.csv` is equal (D13) | `test_determinism.py::test_speed` |
| TC-38 | No GUI import without the GUI | FR-14 | Scenario | none | Run without `--gui` and check `sys.modules` | `tkinter` is not imported | `test_simulation.py::test_no_gui_import` |
| TC-39 | Snapshot data | FR-14 | GUI | none | Take a Snapshot at time t during a run: doors opening, boarding, halfway between floors, leaving | The time is t, not the last event. For each elevator: floor (3.5 at half of the trip 0 to 7), door state, passengers, queue and waiting passengers | `test_gui.py::test_snapshot` |
| TC-40 | Window smoke test | FR-14 | GUI | A display | Open the window, use the keys and close it. Close it in the middle of a run | No error; `output.csv` equals a run without the GUI. Skipped when there is no display | `test_gui.py::test_window_opens`, `test_close_in_the_middle` |
| TC-41 | Drawing checklist | FR-14 | GUI | A display | Run with `--gui`: (1) floors are drawn; (2) elevators move between floors; (3) the view follows the speed | All three are true | Manual |
| TC-42 | CI on two systems | NFR-03 | Scenario (environment) | Pushed repo | GitHub Actions runs `pytest` on Windows and macOS | Both are green | `.github/workflows/test.yml` |
| TC-43 | ESP32 link | FR-15 | ESP | none | **BLOCKED** (D1): after the lecturer's guidance | To be written | not yet |
| TC-44 | Stop order and change of target | FR-16 | Scenario | One elevator, idle at floor 5; `v` 0.8, `a` 0.3, doors 2.0 and 2.5, boarding mean 1.2, `std = 0`, `max_persons` 13 | (a) R1 at t = 0 from 9 to 2. R2 from 6 to 12, run at t = 1, t = 1.8 and t = 1.9. (b) Elevator at 0: R1 at t = 0 from 0 to 5; R2 at t = 1 from 5 to 0. (c) R1 at t = 0 from 9 to 2; R2 at t = 6 from 12 to 15, after braking for 9 started (t = 5) | (a) t = 1 and 1.8: stops 6, 12, 9, 2; R2 PICKUP 5.65, DROPOFF 21.52; R1 33.63, 50.75. t = 1.9: stops 9, 2, 6, 12; R1 9.67, 26.78; R2 40.15, 56.02. (b) One door cycle at 5: R1 DROPOFF and R2 PICKUP 16.62; R2 DROPOFF 32.43. (c) It halts at 9 without opening: R2 16.08, 28.20; R1 44.07, 61.18. By hand, `abs=0.005` | `test_simulation.py::test_stop_order_example` (parametrize) |
| TC-45 | Call while the elevator is at the floor | FR-16, FR-17 | Scenario | As TC-44, one elevator, `max_persons = 2` | Elevator at 0, R1 at t = 0 from 0 to 5, R2 the same trip at: (a) t = 1, doors opening; (b) t = 2.5, boarding; (c) t = 4, closing. (d) Elevator at 5: R1 5 to 9, R2 at t = 2.5 from 5 to 0. (e) As (b) with `max_persons = 1`. (f) Elevator at 0: R1 at t = 0 from 0 to 5; R2 at t = 18 from 5 to 0, the doors closing at 5, the cabin empty | (a) R2 PICKUP 2.00, both DROPOFF 17.82. (b), (c) R2 PICKUP 7.70, both DROPOFF 22.32. (d) no second opening; R2 28.73, 43.35. (e) no second opening, no `R2-2`; R2 31.23, 45.85. (f) R1 DROPOFF 16.62; a second door cycle at 5: R2 PICKUP 22.32, DROPOFF 36.93. By hand, `abs=0.005` | `test_simulation.py::test_late_call` (parametrize) |
| TC-46 | A shared floor proves nothing | FR-10, FR-11 | Unit | Allocator model with one elevator | R1 0 to 5 and R2 8 to 5; R1 has left at 5, `queue` still holds 5 for R2 | The model keeps R1 as left and R2 as waiting; `persons` overrides its count | `test_allocators.py::test_shared_floor` |
| TC-47 | Small steps give the same rows | NFR-01, FR-14 | Scenario | Example configuration with `max_persons = 3`, `evening`, 60 requests | Call `advance` in steps of 0.33, 7 and 100 s and read a snapshot after each, with both allocators | The rows equal those of `run` (D22) | `test_determinism.py::test_steps_give_the_same_rows` (parametrize) |
| TC-48 | Pace of the view | FR-04, NFR-05 | Unit | none | Speed 20 and a frame of 0.05 s and of 5 s; pause; double and halve near the limits | 1 s and 2 s of virtual time (a frame counts at most 0.1 s); 0 while paused; the speed stays in 1 to 1000 | `test_gui.py::test_pace_follows_the_speed`, `test_pace_caps_a_long_frame`, `test_pace_pause`, `test_pace_limits` |

## 2. Test run log
One row per run. **MEASURED** is a number from a run. **ESTIMATE** is a number without a run. The first row is added after the first run of `python -m pytest -q`.

| Date | Environment (OS) | Command | Result (passed/failed) | MEASURED/ESTIMATE | Notes |
|---|---|---|---|---|---|
| 21/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 3 passed | MEASURED (0.81 s) | TC-01 to TC-03 only (the skeleton smoke tests). Run by the developer |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 39 passed | MEASURED (0.76 s) | After P7.1: TC-01 to TC-05, and tests of the model, rules 6 and 8 and the state message. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 179 passed | MEASURED (0.68 s) | After P7 step 1a: also TC-06 to TC-11, TC-13, TC-16 to TC-19, and tests of `Elevator` with the TC-44 numbers (TC-44 itself runs in step 1b) and 100 random runs. Run by Claude Code |
| 29/12/2026 | GitHub Actions, `windows-latest` and `macos-15-intel`, Python 3.11 | `python -m pytest -q` | Both jobs passed | MEASURED (commit `6193a4c`) | TC-42: the first run on macOS (NFR-03) |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 208 passed | MEASURED (0.89 s) | After P7 step 1b: also TC-12, TC-15, TC-27, TC-28, TC-30, TC-44, and Nearest without "expected full" (part of TC-21). Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 223 passed | MEASURED (0.89 s) | After P7 step 2a: also TC-29, TC-45, retry ids that do not collide with the input, and random runs with full elevators. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 253 passed | MEASURED (2.76 s) | After P7 step 2b: also TC-20, TC-26, TC-46, all of TC-21, and tests of the allocator's model (empty queue, `expected_full` always ends, random runs with a wrong model). Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 286 passed | MEASURED (3.13 s) | After P7 step 3: also TC-35, TC-32, and tests of the generator (order of equal times, direction, entrance, peak, `day`). Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 301 passed | MEASURED (10.45 s) | After P7 step 4: also TC-24, TC-25, TC-36, and tests of bad files. `summarize` gives the same numbers as the tables already in `results.md`. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 317 passed | MEASURED (17.28 s) | Before P7 step 5: also tests of doors that open at once (`door_open_s = 0`), the allocator's model against the Simulator on random runs with `std = 0` (`test_model_follows_the_simulator`), lines of spaces in a CSV, and `compare.py`. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q` | 378 passed | MEASURED (13.84 s) | After P7 step 5: also TC-22, TC-23, TC-31, TC-33, TC-34, the cost of Insertion by hand, and a model with riders for both directions. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q`, in three parts at the same time | 407 passed | MEASURED (longest part 21.77 s) | After P7 step 6: also TC-37 to TC-40, TC-47, TC-48. TC-41 is manual (next row). The capture mode is now `sys`: with the default (`fd`), `tkinter` failed at random to read its own files in 15 of 24 runs of `test_gui.py`, with `sys` in 0 of 24. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `python -m elevator_sim ... --gui --speed 5`, `evening` 100, both allocators | TC-41 passed | Manual | All three points of TC-41. Also: dragging the window does not make the time jump; at the end FINISHED is shown and closing prints the summary. Checked by the developer |
| 29/12/2026 | Windows 11, `.venv` | `.\.venv\Scripts\python -m pytest -q`, in two parts at the same time | 407 passed | MEASURED (longest part 18.38 s) | After the new look of the window (`gui/window.py` only). Also: `evening` 100 with both allocators in the window at x1000, watched to the end and closed early: `output.csv` equals a run without the GUI. Run by Claude Code |
| 29/12/2026 | Windows 11, `.venv` | `python -m elevator_sim ... --gui --speed 5`, `evening` 100, both allocators | TC-41 passed | Manual | Again, on the new look of the window. Checked by the developer |

## 3. Acceptance criteria
| AC | Tests |
|---|---|
| AC-1 Reads `requests.csv`, writes `output.csv` | TC-10, TC-15, TC-27 |
| AC-2 Same inputs, same output; randomness only in the Simulator and the Generator | TC-18, TC-26, TC-32, TC-33 |
| AC-3 Invalid input is rejected | TC-04 to TC-09, TC-12, TC-13 |
| AC-4 A GUI exists, and the Simulator runs without it | TC-38, TC-39, TC-40, TC-41, TC-47 |
| AC-5 The allocator does not import the Simulator | TC-14, TC-26 |
| AC-6 Both allocators report their sums | TC-31, TC-34 (and S2, S3 in P8) |
| AC-7 Metrics are computed from `output.csv` (and `requests.csv`, to group repeats) | TC-24, TC-25 |

## 4. Reference scenarios (FR-11, D15)
- **S1, by hand, an assert test.** Its own small config, not a copy of the contract: two identical elevators, floors 0 to 20, `std = 0`; E1 starts at floor 5, E2 at floor 8. R1 at t = 0 from 5 to 20; R2 at t = 1 from 6 to 0. Nearest gives R2 to E1 (distance 1), which first goes up to 20; Insertion gives it to E2. The expected output is computed by hand and saved as a golden file in `tests/data/s1/` (`config.json`, `requests.csv`, `expected_output.csv`). The sums are 98.97 s for Nearest and 52.15 s for Insertion.
- **S2 (pattern `morning`) and S3 (pattern `day`):** from the Generator, with the config of the contract example and a fixed seed (42, our choice). They are **measurements** for P8, with no assert. If Insertion is worse, `results.md` reports it as it is. The number of requests is set in P8.
- **P8 extension (only if there is time, cut first):** run S2 and S3 on 10 seeds (ESTIMATE), both allocators on the same input. Report how many seeds Insertion won and the mean difference, with no statistical test. With no time: one seed.

## 5. Expected rows of TC-29
Rows are in the order they are recorded.
```
R1,0.00,0,5,E1,ASSIGN,0
R2,0.00,0,5,E1,ASSIGN,0
R1,2.00,0,5,E1,PICKUP,0
R2-2,2.00,0,5,E1,ASSIGN,0
R1,16.62,0,5,E1,DROPOFF,5
R2-2,31.23,0,5,E1,PICKUP,0
R2-2,45.85,0,5,E1,DROPOFF,5
```

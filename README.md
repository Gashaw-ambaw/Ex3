# Ex3 – Smart Elevator Allocation System

A building has several elevators. Passengers enter their destination floor before boarding (destination dispatch).
For each call, an online allocation algorithm picks one elevator at once, without knowledge of future calls.
The goal is to minimize the total time of all requests (from the call until the doors open at the destination).
A PC simulator replays time-based requests and talks to the algorithm only through the shared contract
(`docs/contract/CONTRACT.md`). Running the same algorithm on an ESP32 board is planned next; it is not built yet.

**Status:** the PC part works: a request generator, the simulator, two allocators (Nearest and Insertion), a window (`--gui`), a summary after each run, and a comparison of the allocators (`docs/results.md`). There are 441 tests. **Next:** the ESP32 part (assignment item 11), which waits for the lecturer's guidance, and the conclusions in `docs/results.md`.

`config/example.config.json` is a copy of `docs/contract/example.config.json`. If the contract changes, update the copy too.

## Documents
`docs/`: `sow.md`, `srs.md`, `use_cases.md`, `sdd.md`, `edd.md`, `api.md` (messages: `docs/contract/`), `stp.md`, `std.md`, `tools_report.md`, `decisions.md`, `results.md`. AI use is logged in `AI_USAGE.md`. "Key points" in the documents are my own notes from the lectures; they are not in the repo.

## IDs
Each kind of item has a prefix and a running number, so one file can point to another by ID. Prefixes with a number in the lectures or the assignment: none, so these are ours.

| Prefix | Item | Where |
|---|---|---|
| A1-A12 | the 12 assignment items | `sow.md` section 2 |
| AC-1.. | acceptance criteria | `sow.md` section 5 |
| D1.. | decisions | `decisions.md` |
| FR-01.., NFR-01.. | requirements | `srs.md` |
| Q-1.. | open questions | `srs.md` section 7 |
| UC-01.. | use cases | `use_cases.md` |
| CMP-01.. | components | `sdd.md` |
| MSG-01.. | messages | `api.md` |
| TC-01.. | test cases | `std.md` |

Chain: A -> FR/NFR -> UC -> CMP -> TC (the traceability table in `srs.md`). Contract sections are cited as "contract 12"; roadmap steps are P1.2 and so on.

## Setup
Python 3.11 or newer. On Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest jsonschema
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m pytest -q
```

On macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest jsonschema
export PYTHONPATH=src
.venv/bin/python -m pytest -q
```

Set `PYTHONPATH` again in every new terminal. The commands below are for Windows; on macOS write `.venv/bin/python` instead of `.\.venv\Scripts\python`. On macOS, `--gui` needs a Python with `tkinter` (`docs/tools_report.md`).

The `pytest` command runs the tests. They also run on Windows and macOS in GitHub Actions (`.github/workflows/test.yml`, NFR-03), and are listed in `docs/std.md`.

## Run a simulation

```powershell
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --out out/output.csv
```

The run prints a summary. To summarize a run that is already on the disk:

```powershell
.\.venv\Scripts\python -m elevator_sim.metrics --output out/output.csv --requests data/requests_sample.csv
```

## Watch a run
Add `--gui` to see the building from the side: the elevators, their doors, the number of passengers, the next stops, and on each floor who waits and for which elevator. `--speed` is 1 (real time) to 1000, default 10. Space pauses, Up and Down double or halve the speed. The result does not depend on the window, also if you close it early.

![The same 100 evening requests at the same moment, with Nearest and with Insertion](docs/images/gui_nearest_insertion.png)

**Demo:** the same requests with the two allocators, side by side. Generate the requests, then run each of the last two commands in its own terminal (set `PYTHONPATH` in both):

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern evening --count 100 --out out/evening100.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator nearest --gui --speed 5 --out out/demo_nearest.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator insertion --gui --speed 5 --out out/demo_insertion.csv
```

Start at x5 to see the doors, then press Up in each window. The run is about 1800 virtual seconds: 6 minutes at x5, 45 seconds at x40. Close each window to print its summary.

## Compare allocators
Runs every seed, pattern and allocator, and writes one table to `out/compare/table.csv`.

```powershell
.\.venv\Scripts\python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 --patterns morning evening --count 100
```

## Generate requests
The seed comes from the configuration. Patterns: `morning`, `lunch`, `evening`, `day` (`docs/edd.md` section 2).

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern morning --count 100 --out out/requests.csv
```

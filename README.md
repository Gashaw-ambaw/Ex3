# Ex3 – Smart Elevator Allocation System

A building has several elevators. Passengers enter their destination floor before boarding (destination dispatch).
For each call, an online allocation algorithm picks one elevator at once, without knowledge of future calls.
The goal is to minimize the total time of all requests (from the call until the doors open at the destination).
A PC simulator replays time-based requests and talks to the algorithm only through the shared contract
(`docs/contract/CONTRACT.md`). Later the algorithm also runs on an ESP32.

**Status: design phase done (SRS to STD written); P7 steps 1a to 6 done: the simulator runs from `requests.csv` to `output.csv` with the Nearest or the Insertion allocator (`--allocator`), and a full elevator leaves passengers behind who call again. Insertion chooses the elevator where the sum of total times grows the least (`docs/results.md` compares the two). The allocator keeps its own model of each elevator and skips one that is expected to be full. A generator writes random request files. Each run ends with a summary (total time, wait, ride, retries). `--gui` shows the run in a window. Next is step 7 (code review). There are 441 tests.**

`config/example.config.json` is a copy of `docs/contract/example.config.json`. If the contract changes, update the copy too.

## Documents
`docs/`: `sow.md`, `srs.md`, `use_cases.md`, `sdd.md`, `edd.md`, `api.md` (messages: `docs/contract/`), `stp.md`, `std.md`, `tools_report.md`, `decisions.md`, `results.md`. AI use is logged in `AI_USAGE.md`.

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

## Run a simulation
After the setup in "Run the tests". On Windows (PowerShell):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --out out/output.csv
```

On macOS:

```bash
PYTHONPATH=src .venv/bin/python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --out out/output.csv
```

The run prints a summary. To summarize a run that is already on the disk:

```powershell
.\.venv\Scripts\python -m elevator_sim.metrics --output out/output.csv --requests data/requests_sample.csv
```

## Watch a run
Add `--gui` to see the building from the side: the elevators, their doors, the number of passengers, the next stops, and on each floor who waits and for which elevator. `--speed` is 1 (real time) to 1000, default 10. Space pauses, Up and Down double or halve the speed. The result does not depend on the window, also if you close it early.

![The same 100 evening requests at the same moment, with Nearest and with Insertion](docs/images/gui_nearest_insertion.png)

**Demo:** the same requests with the two allocators, side by side. Generate the requests, then run each of the last two commands in its own terminal (set `PYTHONPATH` as above in both):

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern evening --count 100 --out out/evening100.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator nearest --gui --speed 5 --out out/demo_nearest.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator insertion --gui --speed 5 --out out/demo_insertion.csv
```

Start at x5 to see the doors, then press Up in each window. The run is about 1800 virtual seconds: 6 minutes at x5, 45 seconds at x40. Close each window to print its summary.

## Compare allocators
Runs every seed, pattern and allocator, and writes one table to `out/compare/table.csv`. With `PYTHONPATH` set as above:

```powershell
.\.venv\Scripts\python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 --patterns morning evening --count 100
```

## Generate requests
The seed comes from the configuration. Patterns: `morning`, `lunch`, `evening`, `day` (`docs/edd.md` section 2). With `PYTHONPATH` set as above:

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern morning --count 100 --out out/requests.csv
```

On macOS use `PYTHONPATH=src .venv/bin/python` with the same arguments.

## Run the tests

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest jsonschema
.\.venv\Scripts\python -m pytest -q
```

The same tests run on Windows and macOS in GitHub Actions (`.github/workflows/test.yml`, NFR-03). The tests are listed in `docs/std.md`.

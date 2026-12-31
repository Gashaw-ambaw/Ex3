# Ex3 – Smart Elevator Allocation System

A building has several elevators. Passengers enter their destination floor before boarding (destination dispatch).
For each call, an online allocation algorithm picks one elevator at once, without knowledge of future calls.
The goal is to minimize the total time of all requests (from the call until the doors open at the destination).
A PC simulator replays time-based requests and talks to the algorithm only through the shared contract
(`docs/contract/CONTRACT.md`). The same algorithm also runs on an ESP32 board, connected over WiFi, with USB as a backup.

**Method:** Insertion gives each passenger to the elevator where everyone together loses the least time (`docs/edd.md` section 3).

**Result:** its sum of total times was smaller than with Nearest, the simple baseline, in 199 of 200 comparisons, and the mean total time was 15% to 67% smaller, depending on the building and the traffic (`docs/results.md`).

**Status:** the PC part and the ESP32 part (assignment item 11) work: a request generator, the simulator, three allocators (Nearest, SCAN-ETA and Insertion), a window (`--gui`), a summary after each run, and a comparison of the allocators (`docs/results.md`). There are 611 tests.

`config/example.config.json` is a copy of `docs/contract/example.config.json`. If the contract changes, update the copy too. The other files in `config/` are the buildings of `docs/results.md`.

## Folders
```
config/            buildings (JSON)
data/              sample requests and a saved Nearest output
docs/              design documents, results, and the class contract (docs/contract/)
firmware/esp32/    the board: server, WiFi, install script
src/elevator_sim/  the PC program
  model/           data classes of the contract
  formats/         reads the inputs, generates requests, writes output.csv
  sim/             the simulator: virtual time, elevators, doors
  allocation/      Nearest, SCAN-ETA and Insertion
  comm/            the link to the board
  gui/             the window
tests/             pytest
```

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
| C1-C5 | constraints of the optimization problem | `srs.md` section 1 |
| Q-1.. | questions, all closed | `srs.md` section 7 |
| UC-01.. | use cases | `use_cases.md` |
| CMP-01.. | components | `sdd.md` |
| MSG-01.. | messages | `api.md` |
| TC-01.. | test cases | `std.md` |

Chain: A -> FR/NFR (the "Source" column in `srs.md`), then FR/NFR -> UC -> CMP -> TC (the table in `srs.md` section 8). Contract sections are cited as "contract 12"; roadmap steps are P1.2 and so on.

## Setup
Get the code:
```
git clone https://github.com/Gashaw-ambaw/Ex3.git
cd Ex3
```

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

## Run with the ESP32 board
Insertion runs on the board, and the simulator stays on the PC. First install the board and get its IP address: `firmware/esp32/README.md`. The PC and the board must be on the same network.

```powershell
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator esp32 --board wifi:<IP>
```

Backup, when there is no WiFi: connect the board with a cable and use `--board usb:COM8` (your port). The output is the same as with `--allocator insertion`. If the board does not answer, the run stops with an error.

## Watch a run
Add `--gui` to see the building from the side: the elevators, their doors, the number of passengers, the next stops, and on each floor who waits and for which elevator. `--speed` is 1 (real time) to 1000, default 10. Space pauses, Up and Down double or halve the speed. The result does not depend on the window, also if you close it early.

![The same 100 evening requests at the same moment, with Nearest and with Insertion](docs/images/gui_nearest_insertion.png)

**Demo:** the same requests with Nearest and with Insertion, side by side. Generate the requests, then run each of the last two commands in its own terminal (set `PYTHONPATH` in both):

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern evening --count 100 --out out/evening100.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator nearest --gui --speed 5 --out out/demo_nearest.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator insertion --gui --speed 5 --out out/demo_insertion.csv
```

Start at x5 to see the doors, then press Up in each window. The run is about 1800 virtual seconds: 6 minutes at x5, 45 seconds at x40. Close each window to print its summary.

## Compare allocators
Runs every seed, pattern and allocator, and writes `table.csv` (every run) and `summary.csv` (the means over the seeds) to `out/compare/`. The commands of the published results are in `docs/results.md`.

```powershell
.\.venv\Scripts\python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 --patterns morning evening --count 100
```

## Generate requests
The seed comes from the configuration. Patterns: `morning`, `lunch`, `evening`, `day` (`docs/edd.md` section 2).

```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern morning --count 100 --out out/requests.csv
```

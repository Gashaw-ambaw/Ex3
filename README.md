# Smart Elevator Allocation

An elevator system where passengers choose their floor **before** boarding, and an online algorithm gives each of them an elevator at once.

![The same 100 evening requests at the same moment, with Nearest and with Insertion](docs/images/gui_nearest_insertion.png)
*The same 100 requests at the same moment. Left: Nearest. Right: Insertion, our method.*

- **Goal:** the smallest sum of total times, from the call until the doors open at the destination. Future calls are not known.
- **Method:** **Insertion** gives each passenger to the elevator where everyone together loses the least time ([how it works](docs/edd.md)).
- **System:** a simulator with a window on the PC. The same algorithm also runs on an ESP32 board, over WiFi or USB.

## Results
Mean total time per passenger, in seconds, over 4 traffic patterns and 10 seeds:

| Building | Nearest (baseline) | Insertion | Less time |
|---|---|---|---|
| `example`: 23 floors, 2 elevators | 131.2 | **73.2** | 44% |
| `low`: 6 floors, 2 elevators | 41.7 | **32.9** | 21% |
| `identical`: 13 floors, 2 elevators | 55.1 | **39.2** | 29% |
| `tall`: 33 floors, 4 elevators | 80.7 | **44.6** | 45% |
| `small_cars`: 23 floors, 2 elevators for 4 persons | 231.5 | **109.3** | 53% |

Insertion had the smaller sum in **199 of 200** comparisons. The price: 11.5% to 35.9% of the passengers arrive later than with Nearest. More, with a third method and the limits: [results](docs/results.md).

## Quick start
You need Python 3.11 or newer.

**Windows (PowerShell)**
```powershell
git clone https://github.com/Gashaw-ambaw/Ex3.git
cd Ex3
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest jsonschema
$env:PYTHONPATH = "src"
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator insertion --gui
```

**macOS**
```bash
git clone https://github.com/Gashaw-ambaw/Ex3.git
cd Ex3
python3 -m venv .venv
.venv/bin/python -m pip install pytest jsonschema
export PYTHONPATH=src
.venv/bin/python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator insertion --gui
```

A window shows the run. Close it to print the summary; the full output is in `out/output.csv`. Without `--gui` the result is the same.

Set `PYTHONPATH` again in every new terminal. The commands below are for Windows; on macOS write `.venv/bin/python`. The window needs a Python with `tkinter`.

## Usage
**Keys in the window:** Space pauses, Up and Down change the speed. `--speed` sets it at the start (1 is real time, default 10).

**Make requests** (patterns: `morning`, `lunch`, `evening`, `day`) **and run them.** For the picture above, run the second command also with `--allocator nearest`, in another terminal and with another `--out`:
```powershell
.\.venv\Scripts\python -m elevator_sim.formats.generator --config config/example.config.json --pattern evening --count 100 --out out/evening100.csv
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator insertion --gui --out out/evening_insertion.csv
```

**Compare the allocators** (tables in `out/compare/`):
```powershell
.\.venv\Scripts\python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 --patterns morning evening --count 100
```

**Run on the ESP32.** Install the board first ([guide](firmware/esp32/README.md)). Use `wifi:<IP>` on the same network, or `usb:COM8` (your port) with a cable:
```powershell
.\.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator esp32 --board wifi:<IP>
```

## Configuration
One JSON file describes one building: its floors, and for each elevator its floors, capacity, speed and door times. It also holds the `seed`, so the same files always give the same output. To try your own building, copy a file from [`config/`](config/) and change it. The program checks the file and explains what is wrong. All fields: [class contract](docs/contract/CONTRACT.md) (in Hebrew).

## Tests
```powershell
.\.venv\Scripts\python -m pytest -q
```
They also run on Windows and macOS in [GitHub Actions](https://github.com/Gashaw-ambaw/Ex3/actions).

## Project structure
```
config/            buildings (JSON)
data/              sample requests
docs/              design documents and results
firmware/esp32/    the program of the board
src/elevator_sim/  the PC program: simulator, allocators, window, link to the board
tests/             pytest
```

## Documents
| Topic | Files |
|---|---|
| What we build | [Scope of work](docs/sow.md), [requirements](docs/srs.md), [use cases](docs/use_cases.md) |
| How it is built | [Architecture](docs/sdd.md), [detailed design and algorithms](docs/edd.md), [API](docs/api.md), [decisions](docs/decisions.md) |
| How it is tested | [Test plan](docs/stp.md), [test cases and log](docs/std.md) |
| More | [Results](docs/results.md), [existing tools](docs/tools_report.md), [AI use](AI_USAGE.md), [IDs in the documents](docs/ids.md) |

## Contributing, license and contact
A course project (Introduction to Software Engineering, Ariel University), written by one student. For a question or a bug, open an [issue](https://github.com/Gashaw-ambaw/Ex3/issues). License: [MIT](LICENSE).

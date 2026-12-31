# Software Design Description (SDD)

The architecture of the whole system: which components exist, what each one does, and what crosses the borders between them. Status: final (31/12/2026). IDs `FR-xx`, `NFR-xx`, `Q-n` are in `srs.md`; `UC-xx` in `use_cases.md`; `D1`.. in `decisions.md`. "contract n" means section n of `docs/contract/CONTRACT.md`. Classes and formulas are in `edd.md`; message order is in `api.md`.

## 1. Architecture overview
Seven components (CMP-01..07) and one shared package, `model`. `model` holds the contract types (`Request`, `Response`, `ElevatorState`, the elevator spec). It has no logic, so it is not a component. Every component may import it.

```mermaid
flowchart LR
    GEN["CMP-01 Generator"] -- requests.csv --> SIM
    LOAD["CMP-02 Loader (library)"] -. used by .-> GEN
    LOAD -. used by .-> SIM
    SIM["CMP-03 Simulator"] -- "SimulationConfig, Request, ElevatorState" --> ALG["CMP-04 Allocator"]
    ALG -- Response --> SIM
    SIM -- "Request (JSON)" --> LINK["CMP-07 Link"]
    LINK -- Response --> SIM
    LINK <-- "WiFi / USB" --> ESP[("Allocator on ESP32")]
    SIM -- snapshot --> GUI["CMP-06 GUI"]
    SIM -- output.csv --> MET["CMP-05 Metrics"]
```

The Simulator talks to one Allocator interface. Behind it is either CMP-04 on the PC or CMP-07, which forwards the same messages to the ESP32 (D9).

## 2. Component responsibilities
| ID | Component | Does | Does not | Requirements |
|---|---|---|---|---|
| CMP-01 | Generator | Writes `requests.csv` from a configuration, a pattern, a number of requests and the seed. It draws the random requests from the seed (srs C5) | Run a simulation | FR-03, NFR-01 |
| CMP-02 | Loader | Reads and checks the configuration and `requests.csv` (schema and contract 13 rules). A library called by CMP-01 and CMP-03, not a program | Draw random values | FR-01, FR-02 |
| CMP-03 | Simulator | Runs virtual time (the speed-up only sets the pace of the GUI); moves elevators; draws boarding times from the seed; sends each Request at its time only; checks each Response and times it (NFR-02); orders the stops (D7); writes `output.csv`, then calls CMP-05 on it to show the summary (UC-01) | Choose an elevator | FR-04..09, FR-12, FR-16, FR-17, NFR-01, NFR-05 |
| CMP-04 | Allocator | Gets `SimulationConfig` once, then Requests and ElevatorState; returns a Response. Nearest first, then one smarter method, Insertion; SCAN-ETA is one more competitor (D25). Keeps its own model of each elevator and corrects it from each ElevatorState | Import the Simulator; use randomness; read or write files | FR-10, FR-11, NFR-02, NFR-04 |
| CMP-05 | Metrics | Reads `output.csv` and `requests.csv` (to tell a repeated request from an original one) and computes the sum of total times, mean wait, mean ride, mean and maximum total time, maximum wait, the number of repeated requests and the passengers served by each elevator. A repeated request is grouped with the first one (Q-1). Works on any valid `output.csv`; repeated requests are grouped only if their ids follow Q-1 | Run a simulation | FR-13 |
| CMP-06 | GUI | Draws the floors and the elevators from the Simulator's snapshot as time runs (D10). Sets the pace of the view: speed-up and pause (D22) | Change the events, their order or the output. A pause only holds the view; closing the window does not cancel the run | FR-04, FR-14, NFR-05 |
| CMP-07 | Link | Looks like an Allocator to the Simulator; turns each message into JSON (contract), sends it to the ESP32 and returns the Response | Choose an elevator, also when the board fails: then the run stops | FR-15 |

Writing `output.csv` is part of CMP-03: only the Simulator knows what happened.

## 3. Interfaces
| Border | What crosses | How |
|---|---|---|
| CMP-01 -> CMP-03 | `requests.csv` (contract 11) | File |
| CMP-02 <- CMP-01, CMP-03 | Configuration and CSV to check; error with file, line or key, and rule | Function call |
| CMP-03 -> CMP-04 | `SimulationConfig` once (contract 4); `Request` (contract 9); `ElevatorState` (contract 8) | In-process call with immutable `model` objects (D9) |
| CMP-04 -> CMP-03 | `Response` (contract 10) | Return value |
| CMP-03 <-> CMP-07 | The same four messages | As above; CMP-07 sends them on as JSON |
| CMP-06 -> CMP-03 | The virtual time to advance to (D22) | Function call `advance`. It cannot change what happens, only how far the run is |
| CMP-03 -> CMP-06 | Snapshot: floor, doors, passengers, next stops and waiting passengers of each elevator at the current time | Read only. An internal type of the Simulator, not a contract message; defined in `edd.md` |
| CMP-03 -> CMP-05 | `output.csv` (contract 12) | File |

A test sends every message through JSON and back, and checks it against the schema. It shows that the contract is enough and that CMP-04 uses nothing else (NFR-04). When `ElevatorState` is sent: `api.md` section 2 (Q-4, closed).

## 4. Data flow
1. The user starts CMP-01 and gets `requests.csv`.
2. The user starts a run (UC-01). CMP-03 asks CMP-02 to check the files (UC-03).
3. CMP-03 sends `SimulationConfig` to the Allocator (CMP-04, or CMP-07).
4. Virtual time runs. At each request time CMP-03 sends the ElevatorState messages and then the Request; the Allocator returns a Response; CMP-03 checks it and records ASSIGN (UC-02).
5. CMP-03 moves the elevators, draws boarding times, and records PICKUP and DROPOFF. CMP-06 draws each step if it is on.
6. At the end CMP-03 writes `output.csv` and calls CMP-05 on it to show the summary (UC-01 step 6). CMP-05 also runs alone on any valid `output.csv`.

## 5. Deployment
| Where | What runs |
|---|---|
| PC | CMP-01, CMP-02, CMP-03, CMP-05, CMP-06, CMP-07, and CMP-04 when not on the board |
| ESP32 | CMP-04 with a small version of `model`, and the board side of CMP-07: a server that reads the messages over USB and WiFi. Gets `SimulationConfig` once at the start of each run |

All components run on Windows and macOS (NFR-03). The board runs MicroPython (D23) and is connected over WiFi or USB. CMP-04 uses no outside libraries and only the contract messages, so the same files run on both.

## 6. Design decisions
- D1, D23: Insertion also runs on the ESP32, in MicroPython. D3, D4: objective and capacity. D6: boarding time depends only on the seed and `request_id`. D7: stop order.
- D8: seven components. D9: the border between Simulator and Allocator. D10, D22: the GUI watches the live run and sets its pace.
- D11: when ElevatorState is sent. D12: the Allocator interface. D13: next-event clock. D14: two copies of the motion formulas.
- D16: the stop order is recomputed from the passengers. D17: boarding is fixed when the doors are fully open. D18: the allocator's own model. D25: SCAN-ETA, a second competitor.

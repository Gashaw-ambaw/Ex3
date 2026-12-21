# Engineering Design Document (EDD)

How each component is built. Status: DRAFT (P4). IDs: `CMP-nn` in `sdd.md`; `FR-xx`, `NFR-xx`, `Q-n` in `srs.md`; `UC-xx` in `use_cases.md`; `D1`.. in `decisions.md`; `MSG-nn` in `api.md`. "contract n" means section n of `docs/contract/CONTRACT.md`. Message order and the Python interface are in `api.md`.

## 1. Scope and stack
Python 3.11 or newer (`pyproject.toml`). CMP-04 uses only the standard library and `model`, so it can move to the board (`sdd.md` section 5). Libraries: `jsonschema` (schema check), `pytest` (tests), `tkinter` (GUI, in the standard library). From the standard library: `heapq` (event list), `random`, `csv`, `json`, `pathlib`. Details and rejected tools: `tools_report.md`.

| Component | Folder or file | Note |
|---|---|---|
| model | `model/` | Immutable data classes of the contract. No logic |
| CMP-01 Generator | `formats/generator.py` | |
| CMP-02 Loader | `formats/config_loader.py` | Also reads `requests.csv` |
| CMP-03 Simulator | `sim/` | Also writes `output.csv` (`formats/output.py`); `sim/boarding.py` (new) has `boarding_time` |
| CMP-04 Allocator | `allocation/` | Imports only `model` |
| CMP-05 Metrics | `metrics.py` (new) | Reads `output.csv` only |
| CMP-06 GUI | `gui/` | |
| CMP-07 Link | `comm/` | After the lecturer's guidance (D1) |

The skeleton has gaps to fix in P7.1 (tests first): an abstract `Allocator` class with `on_state` and `on_request` (section 3 and `api.md` say otherwise), one `Elevator` class where this document has `ElevatorSpec` (static) and `Elevator` (dynamic), `config: dict` where this document has the classes `SimulationConfig` and `ElevatorSpec`, a class `Simulator` where this document says `Simulation`, and `check_response_floors` (rule 8), which sits in the Loader file but belongs to the Simulator (section 6).

## 2. Class diagrams
```mermaid
classDiagram
    class ElevatorSpec { +id +floors +initial_floor +max_weight_kg +max_persons +door_open_s +door_close_s +max_speed_floors_per_s +acceleration_floors_per_s2 +boarding_time_s +stops_at(floor) }
    class SimulationConfig { +seed +building +elevators +floor_set() }
    class Request { +request_id +time_s +src +dst }
    class Response { +request_id +elevator_id }
    class ElevatorState { +elevator_id +time_s +floor +queue +persons +load_kg }
    class Simulation { +run(requests) EventLog +snapshot() Snapshot }
    class Elevator { +spec +queue +passengers +position(t) +state(t) ElevatorState +insert(request) }
    class Passenger { +request_id +src +dst +boarding_s }
    class EventLog { +add(event, request, elevator, floor, t) +write_csv(path) }
    class Snapshot { +time_s +elevators }
    class NearestAllocator { +init(config) +allocate(request, states) Response }
    class InsertionAllocator { +init(config) +allocate(request, states) Response }
    Simulation --> Elevator
    Simulation --> EventLog
    Simulation ..> Snapshot
    Elevator --> ElevatorSpec
    Elevator --> Passenger
    Simulation ..> NearestAllocator : any allocator
    NearestAllocator ..> SimulationConfig
    InsertionAllocator ..> SimulationConfig
```

- **`model`** (frozen data classes, no logic): `ElevatorSpec`, `Building` (with its optional metadata, e.g. `lobby_floor`), `SimulationConfig`, `Request`, `Response`, `ElevatorState`. `Person` and `Floor` are not classes (lecturer, key points section 3).
- **`Simulation`**: virtual clock and event loop (section 5). **`Elevator`**: the dynamic elevator, with a reference to its `ElevatorSpec`. **`Passenger`**: a small internal record. **`EventLog`**: collects the rows and writes `output.csv` (contract 12).
- **`Snapshot`**: data only: time and, for each elevator, floor (continuous), door state, passengers and queue. It is read by the GUI (D10) and is not a contract message.
- **Allocators**: `NearestAllocator` and `InsertionAllocator` (section 3). Both have the same two methods and no base class (duck typing, `api.md`).
- **Functions, not classes**: `load_config`, `load_requests`, `generate_requests`, `summarize(output_csv)`, `travel_time`, `stop_time`, `boarding_time`.
- **Metrics under Q-1 (temporary).** A repeated request has the id of the first one plus a suffix: `R5`, then `R5-2`, `R5-3`. Metrics groups rows by the id before the suffix and counts from the first ASSIGN to the last DROPOFF, so the wasted time stays in the objective. The generator makes only ids like `R<n>`. **Not in the contract:** it is a proposal to the lecturer (Q-1). A file from another generator with `-` in its ids may be grouped wrongly.
- **Metrics (CMP-05):** the measures are defined in FR-13 and the grouping in Q-1. `R5` has no DROPOFF of its own: it is grouped with `R5-2`.
- **Generator (CMP-01):** the lecturer asks for realistic patterns such as a morning, a lunch and an evening peak (FR-03). Our proposal: `morning` up from `lobby_floor`, `evening` down to it, `lunch` both ways. Details, times and distributions are fixed in P7.2. Every random draw comes from the seed (C5).
- **Review of SOLID:** after the code is written, without class hierarchies.

## 3. Allocation methods
Interface: `init(config)` once, then `allocate(request, states) -> Response` (`api.md`). The allocator keeps its own model of each elevator (contract 8) and records each Response it gives. It corrects the model from `states` (`floor`, `queue`, and `persons` when present).

**Eligible set.** `E_i` = elevators that stop at `src` and `dst` (srs section 1). From it, remove the elevators expected to be full when they arrive at `src` (D4). If none is left, use `E_i` (D4).

**Nearest (FR-10).** Choose the eligible elevator whose current `floor` is nearest to `src`. On a tie, the first in the configuration. It ignores queues and time on purpose, so that the comparison in UC-06 means something.

**Smarter method: ETA insertion (candidate).** For each eligible elevator, estimate the time at which each passenger assigned to it would finish (the sum over its passengers), once with and once without the new request inserted by the stop-order rule below. Choose the elevator with the smallest increase of the sum. On a tie, the first in the configuration. This also puts passengers who go to the same floors into one car, as destination dispatch asks.
- It is a **candidate only**. The final choice is made in P7.7, after the Nearest results. No learning and no tuning (D2).
- The comparison is between these two, on the same scenarios and seed (UC-06). A comparison with the literature is outside Ex3 (the lecturer offered it for the course project, key points section 10).
- Complexity: one request costs `O(|E_i| * (queue length + passengers))`. **ESTIMATE:** small, so NFR-02 should not be at risk on a PC; measured in P8.
- Sources for the idea, **abstracts only, not read in full:** [Ansari et al.](https://www.atlantis-press.com/article/126029525.pdf), [arXiv 2208.08948](https://arxiv.org/pdf/2208.08948), [US8104585](https://patents.google.com/patent/US8104585). A KTH thesis reports that reinforcement learning did not help in a small building ([link](https://www.kth.se/social/files/588617c2f276547fe1dbf8d2/AJanssonKUgglaLingvall_dkand15.pdf), abstract only).

**Stop-order rule (D7).** The queue is the list of floors the elevator will stop at, in order. It is made of one or more *sweeps*: runs in one direction. A new passenger `(src, dst)` goes into the first sweep that goes in the passenger's direction and in which `src` is still ahead of the elevator. `dst` goes after `src` in the same sweep, or the sweep is extended to reach it. If there is no such sweep, a new sweep is appended. A floor already in the sweep is not repeated. An idle elevator gets `[src, dst]`.
- The rule is written once, here, and **implemented twice**: in `Elevator.insert` (Simulator) and in the allocators (the Allocator may not import the Simulator, NFR-04). A test gives both the same `queue`, `src` and `dst` and checks that they produce the same queue.
- Details such as an elevator already standing at `src` are fixed by tests in P7.

## 4. Sequences
One request, from the call to DROPOFF. `A` is the allocator (in-process, or CMP-07 in front of the board).

```mermaid
sequenceDiagram
    participant S as Simulation
    participant A as Allocator
    participant E as Elevator
    participant L as EventLog
    S->>A: ElevatorState of every elevator (MSG-02)
    S->>A: Request (MSG-03)
    A-->>S: Response (MSG-04)
    S->>S: check contract 13 rule 8
    S->>E: insert(request)
    S->>L: ASSIGN at t
    E->>E: arrives at src, doors open (t + travel + door_open_s)
    S->>L: PICKUP
    E->>E: close doors, travel to dst, doors open
    S->>L: DROPOFF
```

**Elevator arrives full (FR-17).** Among the passengers waiting at the floor in the elevator's direction, those who board are the ones assigned first (a tie: by `request_id`), up to `max_persons`. This order is our choice (Q-1). Each one left behind gets a new request `R5-2` (then `R5-3`, and so on) sent at the moment the doors open, with the same `src` and `dst`. An elevator that is full counts as expected full (D4), so the repeat goes elsewhere when another elevator is eligible. If all are expected full, D4 still applies: repeats are possible and end as passengers leave. Ties by `request_id` use string order: our reading, to confirm (Q-6). A passenger who goes the other way does not board by D7, and is not "left behind". The first request keeps its ASSIGN row and has no PICKUP (Q-1).

## 5. Time and motion model
`d` is a distance in floors; `v` and `a` come from the elevator spec (floors per second, floors per second squared; contract 7).

**Travel time** (`travel_time(d, v, a)`, a pure function): if `d <= v*v/a` the elevator never reaches `v`, and `t = 2*sqrt(d/a)`; otherwise `t = d/v + v/a`. Constant acceleration is the lecturer's suggestion (key points section 4). The example in contract 12 matches it: E1 from floor 0 to 7 takes `7/0.8 + 0.8/0.3 = 11.42 s`.

**When events are recorded.** PICKUP and DROPOFF are recorded when the doors have opened: arrival time + `door_open_s` (contract 12). Boarding times change only the length of the stop. Check against the example in contract 12: call at 3.10, PICKUP 5.10 (+2.0 door), one passenger boards (1.2) and doors close (2.5), travel 11.42, DROPOFF at `5.10 + 1.2 + 2.5 + 11.42 + 2.0 = 22.22`.

**Stop time** (`stop_time`, a pure function): `door_open_s + (leaving + boarding) * boarding_time + door_close_s`.

**Random boarding time (D6).** In the Simulator each passenger draws **one** value, used for boarding and for leaving (contract 7: the same time is used for leaving). It is a pure function, `boarding_time(seed, request_id, spec)` in `sim/boarding.py`: one standard normal value `z` from `random.Random(f"{seed}:{request_id}")`, then `max(min, mean + std*z)` with the `spec` of the elevator the passenger boards. So `z` depends only on the seed and the `request_id` (D6). A string seed gives the same numbers on every run (Python documentation, not verified here). `R5-2` is a new id, so it draws again. The Allocator has no randomness (C5) and uses `mean`.

**Two copies of the formulas, on purpose (D14).** The Allocator keeps its own model (contract 8), so `travel_time`, `stop_time` and the stop-order rule exist in the Simulator and in the Allocator. A test runs a small scenario and checks that the allocator's estimate of the total time is close to the simulated one.

**Position and `floor`.** `Elevator.position(t)` is continuous; the GUI uses it. `ElevatorState.floor` is the last whole floor the elevator passed (contract 8). So the allocator estimates the position itself and does not trust `floor`.

**Timing of `allocate` (NFR-02).** `Simulation` times each call with `time.perf_counter` and prints the maximum next to the Metrics summary (`api.md` section 5).

**Clock (D13).** Next-event clock: a `heapq` of events (request, arrival, doors open, doors closed), ordered by time and then by sequence number. The time jumps to the next event. So `output.csv` does not depend on the speed-up or on the GUI (NFR-01). **Speed-up affects only the GUI**: it sets how fast the GUI follows virtual time. With the GUI off the run is as fast as it can be (NFR-05).

**Limits.** Floors are discrete (accepted by the lecturer); doors open only at a stop; no elevator out of service (Q-2); `max_weight_kg` is not used (D4).

## 6. Errors and validation
The schema is checked with `jsonschema` against `docs/contract/elevator-contract.schema.json`. The 8 rules of contract 13 are small functions. An error says the **file**, the **line or key**, and the **rule** (FR-01, FR-02).

| Contract 13 rule | Checked by | Function (skeleton) |
|---|---|---|
| 1 | Loader (CMP-02) | `check_unique_elevator_ids` |
| 2 | Loader | `check_elevator_floors_subset` |
| 3 | Loader | `check_initial_floor` |
| 4 | Loader | `check_range_min_max` |
| 5 | Loader | `check_boarding_min_le_mean` |
| 6 | Loader, on `requests.csv` | `check_request_floors` |
| 7 | Loader | `check_lobby_floor` |
| 8 | Simulator, on each Response | `check_response_floors` (moves to `sim/` in P7.1) |

Invalid input stops the run or the generation before it starts (UC-03). A failed rule 8 stops the run (FR-08).

## 7. Configuration
The configuration file is the contract JSON, and nothing else: no extra keys (contract 2). Run settings are command-line arguments (proposal, final names in P7):
- Run: `--config`, `--requests`, `--allocator` (`nearest` or `insertion`), `--speed`, `--gui`, `--out`.
- Generate: `--config`, `--pattern` (`morning`, `lunch`, `evening`), `--count`, `--out`. The seed comes from the configuration.

## 8. Rejected alternatives
- **Learning-based allocation** (D2): too large for the time.
- **SCAN as the "smart" method:** it is a classic baseline, not an improvement we can justify here; Nearest and insertion differ more in what they use.
- **A network between Simulator and Allocator in the first version** (D9).
- **3D GUI:** out of scope (lecturer: 2D side view is enough).
- **A simulation library (SimPy):** a loop with `heapq` is enough and avoids a dependency (`tools_report.md`).
- **Fixed time step `t = t + dt`** (the lecturer's example; we deviate on purpose): the event times would be rounded to `dt`, so `output.csv` would depend on `dt`.
- **Nearest by time to pickup:** would make Nearest too close to insertion; FR-10 says current floor.

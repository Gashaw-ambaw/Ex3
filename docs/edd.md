# Engineering Design Document (EDD)

How each component is built. Status: final (31/12/2026). IDs: `CMP-nn` in `sdd.md`; `FR-xx`, `NFR-xx`, `Q-n` in `srs.md`; `UC-xx` in `use_cases.md`; `D1`.. in `decisions.md`; `MSG-nn` in `api.md`. "contract n" means section n of `docs/contract/CONTRACT.md`. Message order and the Python interface are in `api.md`.

## 1. Scope and stack
Python 3.11 or newer (`pyproject.toml`). CMP-04 uses only the standard library and `model`, so the same files run on the board (`sdd.md` section 5). Libraries: `jsonschema` (schema check), `pytest` (tests), `tkinter` (GUI, in the standard library). From the standard library: `random`, `csv`, `json`, `pathlib`. Details and rejected tools: `tools_report.md`.

| Component | Folder or file | Note |
|---|---|---|
| model | `model/` | Immutable data classes of the contract. No logic. `formats/messages.py` turns them into message dicts |
| CMP-01 Generator | `formats/generator.py` | |
| CMP-02 Loader | `formats/config_loader.py` | Also reads `requests.csv` |
| CMP-03 Simulator | `sim/` | Also writes `output.csv` (`formats/output.py`); `sim/boarding.py` has `boarding_time` |
| CMP-04 Allocator | `allocation/` | Imports only `model` |
| CMP-05 Metrics | `metrics.py` | Reads `output.csv` and `requests.csv` |
| CMP-06 GUI | `gui/` | `window.py` draws and is the only file that imports `tkinter`; `pace.py` has the speed and the pause |
| CMP-07 Link | `comm/` | `link.py`: `Link` and `connect`. `channel.py`: `UsbChannel`, `WifiChannel` |
| Board side of CMP-07 | `firmware/esp32/` | `server.py`, `wifi.py`, `main.py`, a small `model/` without `dataclasses`; `install.py` runs on the PC and copies them with the files of `allocation/` that Insertion needs |
| none (a script) | `compare.py` | Runs the Generator, the Simulator and Metrics for each seed, pattern and allocator, and writes the tables (UC-06) |
| none (a script) | `gap.py` | Very small cases: tries every plan, and writes how far each allocator is from the best one |

## 2. Class diagrams
```mermaid
classDiagram
    class ElevatorSpec { +id +floors +initial_floor +max_weight_kg +max_persons +door_open_s +door_close_s +max_speed_floors_per_s +acceleration_floors_per_s2 +boarding_time_s +stops_at(floor) }
    class SimulationConfig { +seed +building +elevators +floor_set() }
    class Request { +request_id +time_s +src +dst }
    class Response { +request_id +elevator_id }
    class ElevatorState { +elevator_id +time_s +floor +queue +persons +load_kg }
    class Simulation { +time_s +log +max_allocate_s +mean_allocate_s +allocate_calls +slow_allocate_calls +run(requests) EventLog +start(requests) +advance(until) bool +snapshot() Snapshot }
    class Elevator { +spec +riders +waiting +direction +queue +phase +next_event_s +add(passenger, t) +step(t) +position(t) +state(t) ElevatorState +snapshot(t) ElevatorSnapshot }
    class Passenger { +request_id +src +dst +boarding_s }
    class EventLog { +add(event, request, elevator, floor, t) +write_csv(path) }
    class Snapshot { +time_s +elevators }
    class ElevatorSnapshot { +elevator_id +floor +doors +persons +queue +waiting }
    class Window { +simulation +pace }
    class Pace { +speed +paused +virtual_s(real_s) float +toggle_pause() +faster() +slower() }
    class NearestAllocator { +init(config) +allocate(request, states) Response }
    class InsertionAllocator { +init(config) +allocate(request, states) Response }
    class ScanEtaAllocator { +init(config) +allocate(request, states) Response }
    class Link { +max_compute_ms +mean_compute_ms +init(config) +allocate(request, states) Response +close() }
    class UsbChannel { +send(line) +receive(timeout_s) +close() }
    class WifiChannel { +send(line) +receive(timeout_s) +close() }
    class ElevatorModel { +spec +riders +waiting +direction +queue +phase +next_event_s +add(request, t) +update(t, state) +expected_full(request) bool +finish_sum(new) float +step() +persons() int }
    Simulation --> Elevator
    Simulation --> EventLog
    Simulation ..> Snapshot
    Snapshot --> ElevatorSnapshot
    Window --> Simulation : advance, snapshot
    Window --> Pace
    Elevator --> ElevatorSpec
    Elevator --> Passenger
    Simulation ..> NearestAllocator : any allocator
    Simulation ..> Link : any allocator
    Link --> UsbChannel : one of the two
    Link --> WifiChannel
    NearestAllocator ..> SimulationConfig
    InsertionAllocator ..> SimulationConfig
    NearestAllocator --> ElevatorModel : one for each elevator
    InsertionAllocator --> ElevatorModel : one for each elevator
    ScanEtaAllocator ..> SimulationConfig
    ScanEtaAllocator --> ElevatorModel : one for each elevator
    ElevatorModel --> ElevatorSpec
```

- **`model`** (frozen data classes, no logic): `ElevatorSpec`, `Building` (with its optional metadata, e.g. `lobby_floor`), `SimulationConfig`, `Request`, `Response`, `ElevatorState`. `Person` and `Floor` are not classes (lecturer, key points section 3).
- **`Simulation`**: virtual clock and event loop (section 5). **`Elevator`**: the dynamic elevator, with a reference to its `ElevatorSpec`. It has no clock: the loop calls `step` at `next_event_s`. **`Passenger`**: a small internal record. **`EventLog`**: collects the rows and writes `output.csv` (contract 12).
- **`Snapshot`**: data only: time and, for each elevator, floor (continuous), door state (`closed`, `opening`, or `open` until they are closed again), passengers, queue, and the floors of the passengers who wait for it. It is read by the GUI (D10) and is not a contract message.
- **Allocators**: `NearestAllocator`, `ScanEtaAllocator` and `InsertionAllocator` (section 3). All have the same two methods and no base class (duck typing, `api.md`).
- **`Link`** has the same two methods, and sends each call to the board as one line (`api.md` section 4). On the board, `Server` answers the lines with `InsertionAllocator` and lets one run in at a time, and `Wifi` joins the network and gives it the lines of each TCP connection, in its own thread.
- **Functions, not classes**: `load_config(path)`, `load_requests(path, config)`, `generate_requests(config, pattern, count)`, `write_requests(path, requests)`, `check_output(path, *inputs)`, `summarize(output_csv, requests_csv)`, `format_summary(summary)`, `original_id(request_id, input_ids)`, `travel_time(d, v, a)`, `stop_time`, `boarding_time`, `plan_stops(position, direction, riders, waiting, blocked)`.
- **Repeated requests in Metrics (Q-1).** A repeated request has the id of the first one plus a suffix: `R5`, then `R5-2`, `R5-3`. A retry id is always built from the original id and skips ids already taken: if the input has another passenger `R2-2`, the retry of `R2` is `R2-3`, and the retry of `R2-2` is `R2-2-2`. Metrics reads `requests.csv` too (`original_id`): an id in it is an original passenger; any other id is a retry, and its original is the id without the last `-n`. It counts from the first ASSIGN to the last DROPOFF, so the wasted time stays in the objective. This is our rule and not in the contract, so an `output.csv` of another simulator may name its retries in another way and be grouped wrongly.
- **Metrics (CMP-05):** the measures are defined in FR-13 and the grouping in Q-1. `R5` has no DROPOFF of its own: it is grouped with `R5-2`. `summarize` returns a plain dict, and `format_summary` makes the text, so a script can compare many runs (P8). A passenger without a DROPOFF is an error: a sum without them would look better than it is. An elevator is listed only if it has a row in `output.csv`, because Metrics does not read the configuration.
- **Generator (CMP-01):** the lecturer asks for realistic patterns such as a morning, a lunch and an evening peak (FR-03). All the numbers here are **our choice**, with no source:
  - **Patterns.** `morning`: from the entrance up. `evening`: down to the entrance. `lunch`: half up, half down. 80% of the calls follow the pattern; the other 20% go between two random floors.
  - **Entrance.** 80% of the entrance trips use `lobby_floor`, and the floors below it (parking) share the other 20%. In the contract example, 56% of the entrance trips can then use only E1 (E2 does not stop below 0 or at 1 to 9); with equal shares it would be 82%. `lobby_floor` is optional: without it, floor 0, or the lowest floor if there is no floor 0.
  - **Times.** One window of 30 minutes, with a triangular distribution: few calls at the ends and the peak in the middle.
  - **`day`.** Morning, lunch and evening one after the other, 30 minutes each (90 minutes in all). Each gets a third of the count; what is left goes to the first ones (100 gives 34, 33, 33).
  - Only trips that one elevator can serve are drawn (contract 13 rule 6). Ids are `R1`, `R2`.. in time order; rows with equal times are sorted by id as text (contract 11, Q-6). Every random draw comes from the seed (C5).

**Review of SOLID (31/12/2026, by reading the code; nothing was changed).** No serious problem. The weak points are accepted for this size of project:

| Principle | Good | Weak |
|---|---|---|
| Single responsibility | Files, metrics, window, link and movement are in separate modules | `ElevatorModel` does several jobs: movement, stop order, correction from the reports, and the cost of Insertion. `Simulation` also measures the time of `allocate` |
| Open/closed | A new allocator is one class and one line in `ALLOCATORS`; the Simulator does not change | The board's `server.py` always creates `InsertionAllocator` |
| Liskov substitution | Nearest, SCAN-ETA, Insertion and `Link` replace each other in the Simulator | There is no common type (D12), so a missing method is found only when the program runs |
| Interface segregation | An allocator has two methods, `init` and `allocate` | The window gets the whole `Simulation`, and uses only `advance`, `snapshot`, `time_s` and `config` |
| Dependency inversion | `Simulation` gets its allocator and `Link` its channel from outside; `allocation` imports only `model` (TC-26) | `Simulation` creates `EventLog` itself. `compare.py` takes the list of allocators from `__main__.py`; its own module would be cleaner |

Not part of SOLID, but the largest weak point: the movement and stop rules exist twice (D14), so a change must be made in both places. The tests of TC-20 compare the copies.

## 3. Allocation methods
Interface: `init(config)` once, then `allocate(request, states) -> Response` (`api.md`). 

**Smarter method: Insertion (D21).** It is based on a known method, ETD (Estimated Time to Destination); see "Source" below. In one sentence: give the passenger to the elevator where everyone together loses the least time. For each new request:
1. Take the elevators that stop at `src` and at `dst`, without those expected to be full (D4).
2. For each of them, run its model (the allocator model below, D18) forward **without** the new passenger, and add up the arrival times of the passengers it already has.
3. Do the same **with** the new passenger.
4. The difference, minus the time of the call, is the **added time**: the total time of the new passenger, plus the delay of all the others.
5. Choose the elevator with the smallest added time. On a tie, the first in the configuration.
6. The choice is final. Remember the passenger in the model of that elevator, for the next requests.

**Example (scenario S1, `std.md` section 4).** Two equal elevators. E1 is at floor 5 and already has R1, from 5 to 20. E2 is empty at floor 8. At t = 1, R2 calls from 6 to 0.

| Elevator | Sum without R2 | Sum with R2 | Added time |
|---|---|---|---|
| E1 | 29.12 (R1) | 29.12 + 70.85 = 99.97 | 99.97 - 29.12 - 1 = **69.85 s** |
| E2 | 0 (empty) | 24.03 | 24.03 - 0 - 1 = **23.03 s** |

E1 must first go up to 20 with R1 and only then come back for R2. So Insertion chooses E2. Nearest chooses E1, because floor 5 is nearer to 6 than floor 8. The sum of total times is 98.97 s with Nearest and 52.15 s with Insertion. Here R1 is not delayed; when others are delayed, their delay is part of the added time.

**Eligible set.** `E_i` = elevators that stop at `src` and `dst` (srs section 1). From it, remove the elevators expected to be full when they arrive at `src` (D4). If none is left, use `E_i` (D4).

**Nearest (FR-10).** Choose the eligible elevator whose current `floor` is nearest to `src`. On a tie, the first in the configuration. It ignores queues and time on purpose, so that the comparison in UC-06 means something.

**SCAN-ETA (competitor): SCAN stop order with an ETA choice.** Choose the eligible elevator that is expected to open its doors for the passenger first (ETA, estimated time of arrival). On a tie, the first in the configuration.
- **It is not a full SCAN system.** Every allocator here gets the same SCAN-like stop order from the Simulator (D7: finish the direction, then turn back). SCAN-ETA only adds a choice that fits it: whose sweep reaches the passenger first.
- **Fair to Insertion:** the same elevator model with all the stops on the way, the same check "expected full" (D4), the same rule for who is left behind (D20), and nothing to tune. The only difference is the cost: SCAN-ETA does not count the ride of the new passenger or the delay of the others.
- ETA is the method that the ETD paper compares with (its sections 1 and 4).
- Code: `allocation/scan_eta.py`. It runs on the PC only; the board does not get this file.

**Insertion, details.**
- The stops are planned by `plan_stops` below, so passengers who go to the same floor share a stop when they are in the same car.
- If the new passenger calls after the doors at `src` are fully open, the plan has another door cycle there; its `door_close_s + door_open_s` counts for the new passenger and for everyone it delays.
- A passenger who would be left behind by a full elevator calls again in the same elevator in this run (D20), so their delay counts too.
- Chosen after the comparison with Nearest (D21, `results.md`). No learning and no tuning (D2).
- The comparison is with Nearest and SCAN-ETA, on the same scenarios and seed (UC-06). A comparison with the literature is outside Ex3 (the lecturer offered it for the course project, key points section 10).
- Complexity: for each eligible elevator the model runs forward until its last passenger arrives, and plans the stops again at every stop and for every passenger left behind. So the cost grows faster than the number of passengers `P` who are assigned and not yet delivered. In normal loads the answer is far below the 0.5 s of NFR-02; the times and the limit are in `results.md`, "Known limitations".
- **Source: the ETD method.** R. Smith and R. Peters, "ETD Algorithm with Destination Dispatch and Booster Options", 2002 ([PDF](https://download.peters-research.com/library/ETD_Algorithm_with_Destination_Dispatch_and_Booster_Options.pdf); read in full; the method is in its section 3). Its cost is the same as ours: the time to destination of the new passenger, plus the delay to every other passenger; the smallest cost wins. So the idea is not ours.
- **What we changed or added to fit this project:**
  - Only destination calls. ETD also handles up/down buttons, and estimates the unknown destinations.
  - The times come from our own elevator model, with the stop order of D7, and are corrected from `ElevatorState` (D18).
  - A full elevator: the check "expected full" (D4), and a passenger left behind calls again in the same elevator (D20). The paper only says that a learned capacity factor helps to decide when to bypass a call because the elevator is full; it does not say what happens to a passenger left behind.
  - The same files run on the ESP32 (D23).

**Allocator model (D18).** `allocation/elevator_model.py`, one `ElevatorModel` for each elevator. Nearest uses it only for "expected full" (D4). The allocator records each Response it gives, advances each elevator of its model (contract 8) to `request.time_s` with `plan_stops` and the mean boarding time, and then corrects it from `ElevatorState`, in this order:
1. `dst` not in `queue`: the passenger has left.
2. Otherwise `src` not in `queue`: the passenger is no longer waiting. The model decides whether they are in the cabin or have left, because `dst` may be in the queue for someone else.
3. Otherwise the model decides: the queue holds floors, not passengers, so a floor in it proves nothing about one passenger.

The model applies `max_persons`: a passenger who, by its computation, was on the boarding list and did not fit is removed, because the repeat request replaces them. A later call to a full elevator is kept: that passenger stays assigned.

`persons`, when present, overrides the model's count. Only the difference in the number is kept, without guessing who the passenger is, and it is dropped at the next report: while the model advances it would count someone twice.

**When the report and the model differ in time.** Real boarding times are random, so the model may be early or late:
- **Doors.** The model is opening the doors at the reported floor, but that floor is no longer first in `queue`: the doors have opened, and the model completes this event. This is the usual case for a repeat request.
- **An event at the time of the report.** It may have happened or not, because a request comes before an elevator event of the same time. It has happened if the model's next stop is the reported floor and that floor is no longer first in `queue`; then the model does its events of that moment. With `door_open_s = 0` the arrival and the open doors are such events.
- **Empty `queue`.** The model has no passengers left. The queue is empty as soon as the doors open at the last stop, so if the model is in a door phase at the reported floor, it keeps the phase and its end time. Otherwise it stands idle at the reported floor.
- **Riders for both directions.** Only a wrong guess gives this. At a floor where one of them leaves, the model always opens the doors; without this rule it could move between two floors forever.
- **Other corrections.** If the list of passengers was corrected and the model is not in a door phase at the reported floor, it stands at the reported floor with closed doors and plans again.

**Expected full (D4).** On a copy of the model, add the new passenger and run forward until they board (there is a place) or are left behind (full). An elevator that is full after its doors opened at `src` is full without a run. The run always ends: with no next event, or after `6 * (passengers + 1) + 3` events (at most 2 stops for a passenger, 3 events for a stop), the answer is full. It does not know future calls: a later passenger who boards earlier on the way can take the place.

The door state is an **estimate** (boarding times are random); an error changes only the quality of the choice. The model uses plain classes and no PC-only libraries, so it also runs on the board.

**Stop-order rule (D7, D16): `plan_stops(position, direction, riders, waiting, blocked)`.** A pure function. The elevator keeps its riders and its waiting passengers and recomputes the stops from them after every change; no list of floors is edited. The result is the floors in order (`ElevatorState.queue`).
- **`direction`** is the direction of motion (srs section 3). No riders and no calls: none, and the first call sets it (toward `src`; if the elevator stands at `src`, the passenger's direction). Empty cabin on the way to a pickup: toward the next stop. With riders: their direction.
- **`position`** is the first floor where the elevator can still stop (section 5).
- **`blocked`** is the current floor when the cabin is full or a passenger just failed to board there, else none.
- **Pass 1**, in `direction`: the `dst` of every rider, and `src` and `dst` of the waiting passengers who go that way and whose `src` is ahead. **Pass 2**, the other direction: all waiting passengers who go that way. **Pass 3**, `direction` again: the waiting passengers whose `src` is behind.
- A floor is not repeated inside a pass, and the same floor at the end of one pass and the start of the next is one stop. An idle elevator with one call gets `[src, dst]`.
- **Boarding list (D17).** It is fixed when the doors are fully open: everyone waiting there who goes in the elevator's direction, including calls that arrived while the doors were opening.
- **Turn at a stop.** Passengers leave first. If nothing is left ahead in the current direction, the direction flips at the same stop and those waiting board, with no extra door cycle.
- **Later calls (D17).** A call at the current floor that arrives after the boarding list is fixed (boarding or closing) gets another stop there after the doors close, if it goes in the elevator's direction and the cabin is not full. With riders, or calls ahead, a passenger going the other way waits for the later pass. With neither, the direction becomes theirs and they get a new door cycle after the doors close.
- **Behind.** A call waiting at the `blocked` floor counts as behind: the elevator leaves and comes back.
- **Stop without opening.** The doors stay closed only if nobody leaves and nobody waits there in the elevator's direction (possible when a new call changed the plan after braking started). A planned pickup opens also when the cabin is full, and those who cannot board send a repeat (FR-17).
- The rule is written once, here, and **implemented twice** (D14): in the Simulator and in the allocator (the Allocator may not import the Simulator, NFR-04). A test gives both the same passengers, position, direction and `blocked` and checks that they produce the same stops.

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
    S->>E: add(passenger, t)
    S->>L: ASSIGN at t
    E->>E: arrives at src, doors open (t + travel + door_open_s)
    S->>L: PICKUP
    E->>E: close doors, travel to dst, doors open
    S->>L: DROPOFF
```

**Elevator arrives full (FR-17).** Among the passengers on the boarding list (section 3), those who board are the ones assigned first (a tie: by `request_id`), up to `max_persons`. This order is our choice (Q-1). Each one left behind gets a new request `R5-2` (then `R5-3`, and so on) sent when the doors are fully open, with the same `src` and `dst`. An elevator that is full counts as expected full (D4), so the repeat goes elsewhere when another elevator is eligible. If all are expected full, D4 still applies and the same elevator may get it: it does not open again (D17), so the passenger waits until it comes back. Time always advances between two tries. Ties by `request_id` use text order (Q-6). A passenger who goes the other way does not board by D7, and is not "left behind". The first request keeps its ASSIGN row and has no PICKUP (Q-1).

## 5. Time and motion model
`d` is a distance in floors; `v` and `a` come from the elevator spec (floors per second, floors per second squared; contract 7).

**Travel time** (`travel_time(d, v, a)`, a pure function): if `d <= v*v/a` the elevator never reaches `v`, and `t = 2*sqrt(d/a)`; otherwise `t = d/v + v/a`. Constant acceleration is the lecturer's suggestion (key points section 4). The example in contract 12 matches it: E1 from floor 0 to 7 takes `7/0.8 + 0.8/0.3 = 11.42 s`.

**Change of target while moving.** The next stop may change only before the elevator starts to brake for the nearer of the old and the new floor. Until then both profiles are the same, so `arrival = departure_time + travel_time(new distance)`. Braking starts `sqrt(d/a)` after departure if `d <= v*v/a`, else `d/v` after it. After that the elevator is committed to the old floor.

**When events are recorded.** PICKUP and DROPOFF are recorded when the doors have opened: arrival time + `door_open_s` (contract 12). Boarding times change only the length of the stop. A passenger on the boarding list called before that moment, so PICKUP is never before ASSIGN. Check against the example in contract 12: call at 3.10, PICKUP 5.10 (+2.0 door), one passenger boards (1.2) and doors close (2.5), travel 11.42, DROPOFF at `5.10 + 1.2 + 2.5 + 11.42 + 2.0 = 22.22`.

**Stop time** (`stop_time`, a pure function): `door_open_s` + the boarding times of everyone who leaves or boards + `door_close_s`. In the Simulator each passenger has their own time (D6). The Allocator uses the mean, so there it is `door_open_s + (leaving + boarding) * mean + door_close_s`.

**Random boarding time (D6).** In the Simulator each passenger draws **one** value, used for boarding and for leaving (contract 7: the same time is used for leaving). It is a pure function, `boarding_time(seed, request_id, spec)` in `sim/boarding.py`: one standard normal value `z` from `random.Random(f"{seed}:{request_id}")`, then `max(min, mean + std*z)` with the `spec` of the elevator the passenger boards. So `z` depends only on the seed and the `request_id` (D6). A string seed gives the same numbers on every run (Python documentation, not verified here). `R5-2` is a new id, so it draws again. The Allocator has no randomness (C5) and uses `mean`.

**Two copies of the formulas, on purpose (D14).** The Allocator keeps its own model (contract 8), so `travel_time`, `stop_time` and `plan_stops` exist in the Simulator and in the Allocator. A test runs a small scenario and checks that the allocator's estimate of the total time is close to the simulated one.

**Position and `floor`.** `Elevator.position(t)` is continuous; the GUI uses it. `ElevatorState.floor` is the last whole floor the elevator passed (contract 8). So the allocator estimates the position itself and does not trust `floor`.

**Timing of `allocate` (NFR-02).** `Simulation` times each call with `time.perf_counter` and prints the mean, the maximum and the number of calls above 0.5 s next to the Metrics summary (`api.md` section 5).

**Clock (D13).** Next-event clock. Each elevator knows its own next event (arrival, doors open or doors closed), and the loop takes the earliest of these and the next request. There is no event list, so a change of target leaves no old event to remove. At equal times the request goes first (a passenger who calls as the doors become fully open boards), then the elevators in configuration order. The time jumps to the next event. So `output.csv` does not depend on the speed-up or on the GUI (NFR-01). **Speed-up affects only the GUI**: it sets how fast the GUI follows virtual time. With the GUI off the run is as fast as it can be (NFR-05).

**Following the run (D22).** `run` is `start` and then `advance` with no limit. The window calls `advance(until)` about 30 times per second: it does every event up to `until`, and the snapshot is at `until`, not at the last event, so the movement is smooth. `until` grows by the real time of the frame times the speed. A frame counts at most 0.1 s of real time, so a frozen or dragged window does not jump.

**Limits.** Floors are discrete (accepted by the lecturer); doors open only at a stop; no elevator out of service (Q-2); `max_weight_kg` is not enforced, because a Request has no weight (contract 9, D4). **Known limitation:** in a lobby rush the doors may open and close several times, until the elevator is full (D17).

## 6. Errors and validation
The schema is checked with `jsonschema` against `docs/contract/elevator-contract.schema.json`. The 8 rules of contract 13 are small functions. An error says the **file**, the **line or key**, and the **rule** (FR-01, FR-02).

| Contract 13 rule | Checked by | Function |
|---|---|---|
| 1 | Loader (CMP-02) | `check_unique_elevator_ids` |
| 2 | Loader | `check_elevator_floors_subset` |
| 3 | Loader | `check_initial_floor` |
| 4 | Loader | `check_range_min_max` |
| 5 | Loader | `check_boarding_min_le_mean` |
| 6 | Loader, on `requests.csv` | `check_request_floors` |
| 7 | Loader | `check_lobby_floor` |
| 8 | Simulator, on each Response | `check_response_floors` |

Invalid input stops the run or the generation before it starts (UC-03). So does an output path that is one of the input files (under any name, or a link) or that cannot be written: `check_output` in `formats/output.py`. An old output file changes only after the run succeeded. A failed rule 8 stops the run (FR-08).

## 7. Configuration
The configuration file is the contract JSON, and nothing else: no extra keys (contract 2). Run settings are command-line arguments:
- Run: `--config`, `--requests`, `--allocator` (`nearest`, `scan_eta`, `insertion` or `esp32`), `--board` (`usb:PORT` or `wifi:IP`; needed with `esp32` and only with it), `--speed`, `--gui`, `--out`. `--speed` is 1 to 1000, default 10, and has an effect only with `--gui`.
- Generate: `--config`, `--pattern` (`morning`, `lunch`, `evening`, `day`), `--count`, `--out`. A separate command: `python -m elevator_sim.formats.generator`. The seed comes from the configuration.
- Compare: `python -m elevator_sim.compare`, with `--config`, `--seeds`, `--patterns`, `--allocators`, `--count` and `--out` (a folder). It writes `table.csv` (one row for each run) and `summary.csv` (one row for each pattern and allocator). A value given twice is an error. The allocators are compared with the first one in the list; "arrives later" is defined in `results.md`.
- Gap to the best plan: `python -m elevator_sim.gap`, with `--configs`, `--seeds`, `--patterns`, `--size` (passengers in a case, default 12) and `--out`. The number of plans is the product of the choices of every passenger, so 12 passengers in `tall` can take many minutes.
- Summary of a run that is already on the disk: `python -m elevator_sim.metrics`, with `--output` and `--requests`.

## 8. Rejected alternatives
- **Learning-based allocation** (D2): too large for the time.
- **SCAN as the "smart" method:** it is a classic baseline, not an improvement. Its stop order is already in the Simulator (D7), and with an ETA choice it is the competitor SCAN-ETA (section 3).
- **A network between Simulator and Allocator in the first version** (D9).
- **3D GUI:** out of scope (lecturer: 2D side view is enough).
- **A simulation library (SimPy):** a simple loop over the next events is enough and avoids a dependency (`tools_report.md`).
- **Fixed time step `t = t + dt`** (the lecturer's example; we deviate on purpose): the event times would be rounded to `dt`, so `output.csv` would depend on `dt`.
- **Nearest by time to pickup:** would make Nearest too close to insertion; FR-10 says current floor.

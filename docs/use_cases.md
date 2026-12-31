# Use Cases

How users and components interact with the system. One goal each. Status: final (31/12/2026). IDs `FR-xx`, `NFR-xx` and `Q-n` are in `srs.md`; `D1`, `D2`... are in `decisions.md`; `CMP-nn` are in `sdd.md`. "contract n" means section n of `docs/contract/CONTRACT.md`.

## Actors
| Actor | Role |
|---|---|
| Simulator user | The student. Chooses the files, the seed and the allocator, starts a run, reads the results |
| Request generator | Writes `requests.csv` from a configuration, a pattern and a seed |
| Simulator | Runs virtual time, moves the elevators, sends Requests, writes the output |
| Allocator | Answers each Request with a Response (an elevator id) |
| ESP32 device | Runs Insertion on the board (D1, D23) |

A passenger is not an actor. Passengers are rows in `requests.csv` and `output.csv`.

## Use case list
| ID | Goal | Actor | Detail | Requirements |
|---|---|---|---|---|
| UC-01 | Run a simulation | Simulator user | full | FR-04, FR-05, FR-06, FR-12, FR-13, FR-16, FR-17, NFR-01, NFR-03, NFR-05 |
| UC-02 | Allocate a request | Simulator, Allocator | full | FR-07, FR-08, FR-09, FR-10, FR-11, NFR-02, NFR-04 |
| UC-03 | Reject invalid input | Simulator, Request generator | full | FR-01, FR-02 |
| UC-04 | Generate a request file | Simulator user, Request generator | full | FR-03, NFR-01 |
| UC-05 | Watch a run in the GUI | Simulator user | list only | FR-14 |
| UC-06 | Compare two allocators | Simulator user | list only: run UC-01 twice with the same configuration, requests and seed, once per allocator, and compare the sums of total times (D6 makes it fair). `python -m elevator_sim.compare` does this for many seeds and patterns | FR-10, FR-11, FR-13 |
| UC-07 | Allocate on the ESP32 | Simulator user, Simulator, ESP32 device | full | FR-15 |

## Use case details
**UC-05, short:** the user opens the GUI in UC-01 step 1. It shows the floors and each elevator at its current floor, and updates as virtual time runs (FR-14). Space pauses and continues the view; Up and Down double or halve its speed (1 to 1000, NFR-05). When the run is finished the window stays open; when the user closes it, UC-01 step 6 follows. Closing it earlier does not cancel the run: the rest runs without a view. Without the GUI the run is the same and only the files are written.


### UC-01 Run a simulation
**Actor:** Simulator user. **Precondition:** a configuration file and a `requests.csv` exist.
1. The user chooses the configuration, the requests file, the allocator, the speed-up (NFR-05) and whether to show the GUI (UC-05). The seed is in the configuration (contract 4).
2. The simulator validates the files (UC-03).
3. The simulator sends the SimulationConfig to the allocator once, then starts virtual time. Requests with the same time are sent in `request_id` order (contract 11).
4. At the time of each request the simulator sends it to the allocator (UC-02).
5. Between requests the elevators move, doors open, and passengers board and exit. Each elevator orders its stops by FR-16. Boarding times come from the seed (FR-06).
6. When all requests are served, the simulator writes `output.csv`, then runs Metrics (CMP-05) on it and shows the summary (FR-13), with the mean and the longest `allocate` time and the number of calls above 0.5 s (NFR-02).

**Alternative flows**
- 2a. Input is invalid: UC-03; the run does not start.
- 4a. The allocator's Response is invalid: the run stops with an error (FR-08).
- 5a. An elevator arrives full: the passenger does not board, and the simulator sends a new request with a new `request_id` (FR-17). The ids are `R5`, `R5-2`, and the times count from the first call (Q-1 in `srs.md`).
- 5b. A passenger calls while the elevator is at `src` and travels its way: before the doors are fully open they board at this stop; later, the doors open again after closing, unless the cabin is full (FR-16, D17).

**Result:** `output.csv` with one row per passenger per event (D5) and the summary. The same inputs, seed and allocator give the same file (NFR-01).

### UC-02 Allocate a request
**Actors:** Simulator, Allocator. **Precondition:** a run is in progress (UC-01).
1. The simulator sends a Request (`request_id`, time, `src`, `dst`), just after the ElevatorState of every elevator (`api.md` section 2). It never sends a future request (FR-07).
2. The allocator finds `E_i`: the elevators that stop at both `src` and `dst`. It is never empty, because UC-03 rejects a request that no elevator can serve (contract 13 rule 6).
3. The allocator drops the elevators expected to be full when they arrive at `src` (D4).
4. The allocator picks one elevator and returns a Response with its id.
5. The simulator checks the Response (FR-08) and records ASSIGN.

**Alternative flows**
- 3a. Every elevator of `E_i` is expected to be full: the allocator chooses one of them anyway (D4). If it arrives full, see UC-01 5a.
- 5a. The Response names an elevator that does not stop at `src` and `dst`: the run stops with an error (FR-08).

**Result:** an ASSIGN event for the request. The choice is final.

### UC-03 Reject invalid input
**Actor:** Simulator or Request generator, through the Loader (CMP-02). **Precondition:** the user started a run (UC-01 step 2) or a generation (UC-04). Step 2 is for a run only.
1. The Loader checks the configuration against the schema and the rules of contract 13 (FR-01).
2. The Loader checks `requests.csv` against contract 11 and rule 6 of contract 13 (FR-02).
3. If the checks pass, the run or the generation continues.

**Alternative flows**
- 1a / 2a. A check fails: the run or the generation does not start. It shows the file, the line or key, and the broken rule.

**Result:** a run or a generation starts only on valid input.

### UC-04 Generate a request file
**Actors:** Simulator user, Request generator. **Precondition:** a valid configuration exists.
1. The user chooses a pattern (morning, lunch, evening or day) and a number of requests. The seed comes from the configuration (contract 4).
2. The generator validates the configuration (UC-03).
3. The generator writes `requests.csv` in the format of contract 11.

**Alternative flows**
- 2a. The configuration is invalid: UC-03; no file is written.

**Result:** a `requests.csv` that passes UC-03. The same configuration, pattern, number of requests and seed give the same file (NFR-01).

### UC-07 Allocate on the ESP32
**Actors:** Simulator user, Simulator, ESP32 device. **Precondition:** the program is installed on the board (`firmware/esp32/README.md`), and the board is connected by USB or is on the same WiFi network as the PC.
1. The user starts UC-01 with the allocator `esp32` and the address of the board (USB port or IP address).
2. The Link (CMP-07) waits until the board is ready. From now on the board belongs to this run.
3. The simulator sends the SimulationConfig, and the board starts a new run of Insertion.
4. At the time of each request the simulator sends the ElevatorState of every elevator and the Request. The board chooses as in UC-02 steps 2-4, and returns the Response and its computing time. Virtual time waits for the answer.
5. The simulator checks the Response and records ASSIGN (UC-02 step 5).
6. The run ends as in UC-01 step 6. The summary also shows the mean and the longest computing time on the board. The board is free for another run.

**Alternative flows**
- 2a. The board is not ready in 10 s: the run does not start, and an error is shown.
- 2b. The board is busy with another run: the new run stops at once with an error, and the first run is not affected.
- 3a / 4a. The board answers with an error, does not answer in 10 s, or the connection is lost: the run stops with an error and writes no output. It never switches to the algorithm on the PC (`api.md` section 6).
- 5a. The Response is invalid: as in UC-02 5a.

**Result:** the same `output.csv` as with Insertion on the PC (AC-8). What was checked on the real board, and the limits, are in `results.md`.

# Software Requirements Specification (SRS)

What the system must do. Short, testable, numbered. Status: final (31/12/2026). Section numbers like "contract 12" mean `docs/contract/CONTRACT.md`. "A6" means assignment item 6 (`sow.md` section 2).

## 1. Purpose and optimization problem
The system allocates an elevator to each passenger request at once (online), without knowing future requests.

**Input**
- Floors `F` (integers). Elevators `E`; each elevator `e` has a static spec (contract 7): floors `F_e`, `max_persons`, door times, speed, acceleration, boarding time.
- Requests `r_i = (t_i, s_i, d_i)` in time order, one passenger each.

**Decision.** At time `t_i` choose `a_i` from `E_i = { e : s_i, d_i in F_e }`, using only `r_1..r_i` and the elevator states known up to `t_i`. The choice is final.

**Objective.** Minimize `sum_i T_i`, where `T_i = DROPOFF_i - ASSIGN_i` (contract 12; `ASSIGN_i = t_i`).
Mean wait (`PICKUP - ASSIGN`), mean ride (`DROPOFF - PICKUP`), maximum wait and maximum `T_i` are reported only. They are not part of the objective.

**Constraints**
- C1: persons in a cabin never exceed `max_persons`. The allocator does not assign a request to an elevator that is expected to be full when it arrives at `src` (passengers who leave before that free their places). If every elevator of `E_i` is expected to be full, it chooses one of them anyway (D4). `max_weight_kg` is information from the contract; it is not used in the allocation.
- C2: an elevator stops only at floors of `F_e`.
- C3: motion follows contract 7: constant acceleration, constant speed, equal deceleration.
- C4: the destination does not change after boarding.
- C5: random values (boarding times, generated requests) are drawn only in the simulator and the request generator, from the seed. The allocator uses no randomness.

## 2. Scope
As in `sow.md` section 3. Not repeated here.

## 3. Definitions
- **Request**: a call of one passenger: time, source floor, destination floor.
- **ASSIGN / PICKUP / DROPOFF**: the allocator chose an elevator / the doors opened at the source / the doors opened at the destination.
- **Total time** `T`: `DROPOFF - ASSIGN`. **Wait**: `PICKUP - ASSIGN`.
- **Stop**: one moment when an elevator opens its doors at a floor. It is derived from the PICKUP and DROPOFF rows with the same `elevator_id`, `floor` and `time_s`. A stop where nobody boards or leaves (a full elevator, FR-17) has no such row.
- **Virtual time**: simulated seconds from `t = 0`. The speed-up factor sets how fast it runs.
- **Direction** of an elevator: the direction it moves (up, down, or none when it has no passengers and no calls), not the direction of the passenger it goes to. An empty cabin on the way to a pickup moves toward its next stop; with passengers inside, it is their direction. A floor is *ahead* only if the elevator can still stop there.
- **Seed**: integer that fixes all random values of a run.
- **Allocator**: the component that answers a Request with a Response. **Simulator**: everything else, including the random draws.
- **ElevatorState**: report of one elevator to the allocator (contract 8).
- **SimulationConfig**: the building and the elevator specs. It is sent to the allocator once, before the first request (contract 4). The allocator needs it to compute `E_i`.

## 4. Functional requirements
**Priority:** Must = the assignment or the class contract asks for it, or the system cannot run without it. Should = our own choice or an estimate.

| ID | Priority | Requirement | Source |
|---|---|---|---|
| FR-01 | Must | Load a configuration and reject it if it breaks the schema or the rules of contract 13. The error names the file, the line or key, and the broken rule | A6, contract 4, 13 |
| FR-02 | Must | Load `requests.csv` and reject it if it breaks contract 11 or rule 6 of contract 13. One exception: rows with equal times are accepted in any order and sorted by `request_id` (Q-6). The error names the file, the line, and the broken rule | contract 11, 13 |
| FR-03 | Must | Generate `requests.csv` from a configuration, a number of requests and a seed, with at least a morning, a lunch and an evening pattern | A7, lecturer said |
| FR-04 | Must | Run in virtual time, with a speed-up factor given as a parameter | lecturer said |
| FR-05 | Must | Move elevators by the motion model, with door times and boarding and exit times | contract 7 |
| FR-06 | Must | Draw each boarding time from the seed. A passenger's time depends only on the seed and the `request_id`, not on the order of boarding | contract 7, D6 |
| FR-07 | Must | Send each Request at its time only, never a future request | A2, lecturer said |
| FR-08 | Must | Accept a Response only if the elevator stops at both `src` and `dst`; otherwise the run stops with an error | contract 10, 13 rule 8 |
| FR-09 | Must | Send the ElevatorState of every elevator to the allocator just before each Request (`api.md` section 2) | contract 8 |
| FR-10 | Must | Nearest allocator: choose the elevator whose current floor is nearest to `src`, among the elevators of `E_i` not expected to be full (C1). On a tie, the elevator that comes first in the configuration | A5, lecturer said |
| FR-11 | Must | One smarter allocator. On a reference scenario its sum of total times is not larger than that of Nearest. The scenario (configuration, requests, seed) is defined in `std.md` | A5, SOW 2 |
| FR-12 | Must | Write `output.csv`: one row per passenger per event | A10, contract 12 |
| FR-13 | Must | Report, computed from `output.csv` (and `requests.csv`, to group repeated requests): the sum of total times (the objective), mean wait, mean ride, mean and maximum total time, maximum wait; also the number of repeated requests and the passengers served by each elevator. A repeated request is grouped with the first one (Q-1) | contract 12 |
| FR-14 | Must | Show a 2D side view of the building in a GUI: the floors and the elevators, updated as time runs. The simulator also runs without it | A8, lecturer said |
| FR-15 | Must | Run the allocator on an ESP32 connected by USB or WiFi: the PC sends each Request, the board runs Insertion and returns the Response. A minimal version is required (D1, D23) | A11, SOW 2 |
| FR-16 | Should | An elevator serves the stops ahead in its direction before it turns back. On the way it picks up only passengers who travel in that direction. Such a passenger who calls while the elevator is at `src` boards at this stop if the doors are not yet fully open; after that (boarding or closing), the doors open again once they have closed, if the cabin is not full | D7, D17 |
| FR-17 | Must | If an elevator arrives full, the passenger does not board and the simulator sends a new request with a new `request_id`. A full elevator does not open its doors again for a call at its floor; that passenger stays assigned to it | contract 9, D17 |

## 5. Non-functional requirements
| ID | Priority | Requirement | Source |
|---|---|---|---|
| NFR-01 | Must | The same configuration, requests, seed and allocator give the same `output.csv`. The same configuration, pattern, number of requests and seed give the same `requests.csv` | contract 4, lecturer said |
| NFR-02 | Should | The allocator answers a Request in at most 0.5 s. 0.5 s is an **ESTIMATE**; the measured times and the limit are in `results.md`. **Load:** met with 100 requests in 30 minutes, on the PC and on the ESP32 (`evening`). Not met on the ESP32 with 300 requests in 30 minutes (`evening`). Over WiFi through a phone hotspot, 6 of 700 calls with 100 requests were above 0.5 s (the link, not the computing). The Simulator times each answer and prints the mean, the maximum and the number of calls above 0.5 s next to the summary (`api.md` section 5) | lecturer's example |
| NFR-03 | Should | Runs on Windows and on macOS | CLAUDE.md |
| NFR-04 | Must | The allocator talks to the simulator only through the contract messages, so it can move to the ESP32 unchanged | A3, lecturer said |
| NFR-05 | Should | Speed-up is a parameter from x1 (real time) to x1000. **ESTIMATE** | lecturer said (examples) |

## 6. Constraints
The class contract in `docs/contract/` is fixed: no extra keys, and it is not edited here. A needed change is a proposal to the lecturer.

## 7. Open questions
All questions are closed. Important decisions are in `decisions.md`.
- **Q-1** (closed 29/12, our decision) An elevator arrives full: contract 9 says that the passenger sends a new request with a new `request_id`, but not how to name or count it. **Rule:** the repeats of `R5` are `R5-2`, `R5-3`, and the wait and the total time count from the first call. An id that is not in `requests.csv` is a repeat, and its first id is the id without the last `-n` (`edd.md` section 2). **Why:** the time lost by a full elevator stays in the objective, and Metrics can group the calls of one passenger from the files alone. Details, as the code works:
  - The repeat is sent when the doors are fully open. A full elevator does not open again for it (D17).
  - Who boards first: by ASSIGN order, then by `request_id`. A repeat gets a new place, so a later caller can board first (`results.md`, "Known limitations").
  - A passenger who calls while a full elevator already stands at the floor sends no new request, because it did not *arrive* full for them (D17).
  - Without `persons` (optional in `ElevatorState`), the allocator counts passengers from its own assignments.
- **Q-2** (closed 31/12, our decision) Out of service elevators: out of scope (`sow.md` section 3). **Why:** the class contract is fixed, and `ElevatorState` has no field for it, so the allocator cannot be told that an elevator is out of service. The lecturer raised the subject in class: it could be a dynamic state, and a faulty elevator should not get calls. Supporting it needs a contract change first.
- **Q-3** (closed 31/12, D3) A soft cap on the wait in the smarter allocator, to avoid starvation: no cap. The maximum wait is reported in `results.md`.
- **Q-4** (closed in P5) When is `ElevatorState` sent? Before each Request, for every elevator (`api.md` section 2, D11). NFR-02 then measures computing time only.
- **Q-5** (closed 30/12, D23) The language and the link of the allocator on the ESP32: MicroPython; USB first, then WiFi. The files of `allocation/` move unchanged (NFR-04). MicroPython has no `dataclasses`, so the board has its own small version of `model` with the same fields.
- **Q-6** (closed 29/12, our decision) Contract 11 sorts requests with equal times by `request_id`. The contract defines `request_id` as a string, so the order is text order: `R10` before `R2`.
- **Q-7** (closed 30/12) The guidance was given in class (6/12 and 9/12). The minimum for assignment item 11: the simulator stays on the PC and sends a request, and the board runs the best algorithm and answers with the elevator (D1).

## 8. Traceability
Requirement -> use case -> component (`sdd.md`) -> test case. The test cases are in `std.md`.

| Requirement | Use case | Component | Test case |
|---|---|---|---|
| FR-01, FR-02 | UC-03 | CMP-02 | TC-02 to TC-11, TC-13, TC-55 |
| FR-03 | UC-04 | CMP-01 | TC-35, TC-49, TC-55 |
| FR-04, FR-05, FR-06, FR-12, FR-16, FR-17 | UC-01 | CMP-03; FR-04 also CMP-06 | TC-15 to TC-20, TC-25, TC-27, TC-29 to TC-31, TC-33, TC-37, TC-44, TC-45, TC-48, TC-49 |
| FR-13 | UC-01, UC-06 | CMP-05 | TC-24, TC-25 |
| FR-07, FR-08, FR-09 | UC-02 | CMP-03 | TC-12, TC-28 |
| FR-10 | UC-02, UC-06 | CMP-04 | TC-21, TC-46 |
| FR-11 | UC-02, UC-06 | CMP-04 | TC-22, TC-23, TC-31, TC-34, TC-46, TC-56 |
| FR-14 | UC-05 | CMP-06 | TC-38 to TC-41, TC-47, TC-50, TC-53 |
| FR-15 | UC-07 | CMP-07, CMP-04 | TC-43, TC-51 to TC-54, TC-57 |
| NFR-01 | UC-01, UC-04 | CMP-01, CMP-03 | TC-31 to TC-33, TC-47 |
| NFR-02 | UC-02 | CMP-04 | TC-36 |
| NFR-03, NFR-05 | UC-01 | all, CMP-03, CMP-06 | TC-37, TC-42, TC-48 |
| NFR-04 | UC-02 | CMP-03, CMP-04, CMP-07 | TC-14, TC-20, TC-26 |

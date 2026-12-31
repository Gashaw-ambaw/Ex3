# Scope of Work (SOW)

Agreement before the code: what is delivered, by when, and what is not.

## 1. Objectives
Ex3 of Introduction to Software Engineering (Ariel University): design and build an end-to-end smart elevator allocation system. In a multi-story building, a passenger enters a source and a destination floor and the system assigns an elevator at once, without knowing future requests (an online problem). The objective is to minimize the total time of all requests, from the call until the doors open at the destination.

The system has three parts:
- a PC simulator with a GUI, driven by a time-based request list and a seed for reproducible runs;
- a separate allocation algorithm that talks to the simulator only through the class JSON contract;
- the same algorithm on an ESP32 connected to the simulator by USB or WiFi (a minimal version, see section 2).

## 2. Deliverables
| ID | Assignment item | Deliverable |
|---|---|---|
| A1 | Repo | This GitHub repo |
| A2 | Optimization problem | `docs/srs.md` |
| A3 | High-level design | `docs/sdd.md` |
| A4 | Low-level design | `docs/edd.md`, classes in `src/elevator_sim/model/` |
| A5 | Allocation method | `docs/edd.md`, `src/elevator_sim/allocation/`: Nearest (required) and one smarter method, Insertion (D21); SCAN-ETA is one more competitor (D25) |
| A6 | Simulation parameters (JSON) | `docs/contract/` (agreed in class), `config/` |
| A7 | Request list and generator | `data/requests_sample.csv`, `src/elevator_sim/formats/generator.py` |
| A8 | Simulation and GUI | `src/elevator_sim/sim/`, `src/elevator_sim/gui/` |
| A9 | Testing strategy | `docs/stp.md`, `docs/std.md`, `tests/`, `.github/workflows/test.yml` |
| A10 | Output format | `output.csv` as in contract section 12, `src/elevator_sim/formats/output.py` |
| A11 | ESP32 | `firmware/esp32/`, `src/elevator_sim/comm/`. **A minimal version is required** (D1): the simulator on the PC sends a Request, the ESP32 runs Insertion and returns a Response. The link is USB first, then WiFi (D23); the assignment says BLE or WiFi, and the lecturer accepted a USB cable in class |
| A12 | Conclusion | `docs/results.md` |

## 3. In and out of scope
**In scope:** one building per run; single-passenger requests allocated online; virtual time with speed-up; output as in the contract; a run with or without the GUI.

**Out of scope** (the first five were stated by the lecturer in the lectures)
- Shabbat elevators; only workdays.
- Optimizing the number of elevators (it is given in the configuration).
- Buttons inside the cabin (the destination cannot change after boarding).
- Identifying passengers or the weight of each passenger.
- More than one building, and 3D.
- Cabin sensors (speed, vibrations, door obstructions): the allocator gets only the fields of `ElevatorState` (contract 8).
- Out-of-service elevators (the contract has no field for it; `srs.md`, Q-2).
- Learning-based allocation.

## 4. Milestones
All dates are ESTIMATE. The deadline is 7 January 2027 at 00:00. Planned submission is 5/1; 6/1 is a reserve. The ESP32 part (A11) was done on 30/12-31/12, during P7.

| Phase | Result | Date |
|---|---|---|
| P0 Setup | Repo, contract, skeleton | 4-5/12 |
| P1 SOW | Scope agreed | 5/12 |
| P2 SRS and use cases | Requirements and optimization problem | 15-16/12 |
| P3 SDD | Architecture | 17/12 |
| P4+P5 EDD and API (merged) | Classes, motion model, allocation methods, message flow | 22-23/12 |
| P6 STP and STD | Test plan; design closed | 24/12 |
| P7 Code | Simulator, allocators, GUI | 29/12-2/1 |
| P8 Results | Runs and comparison | 3-4/1 |
| P9 Close | Final README, submission | 5/1 |
| Reserve | Slip buffer | 6/1 |

## 5. Acceptance criteria
The exact tests are in `std.md`.
- AC-1. The simulator reads `requests.csv` and writes `output.csv` in the contract format.
- AC-2. The same configuration and the same seed give exactly the same output, and the same requests from the generator. Random values are drawn only in the simulator and the generator.
- AC-3. A configuration or a request that breaks the contract (schema or the section 13 rules) is rejected.
- AC-4. A GUI exists, and the simulator also runs without it.
- AC-5. The allocator does not import the simulator; they talk only through the contract messages (`srs.md`, NFR-04).
- AC-6. Nearest and one smarter allocator run on the same seed, and each reports its sum of total times (`srs.md`, FR-10, FR-11).
- AC-7. The metrics are computed from `output.csv`, with `requests.csv` to group repeated requests (`srs.md`, FR-13).
- AC-8. Insertion runs on the ESP32 over WiFi, and `output.csv` is the same as in the run on the PC (`srs.md`, FR-15).

## 6. Assumptions and roles
**Roles:** the student develops the whole project; the lecturer approved the class contract, gave the ESP32 guidance and accepts the deliverables.

**Assumptions**
- A11 needs an ESP32 board. The lecturer handed out an ESP32-S3-Zero board that connects to the PC, and gave the guidance in class (6/12 and 9/12).
- The class contract may change; any change is recorded in the project documents.
- The assignment's Q&A points to a class repo for JSON formats and public benchmarks: https://github.com/aviya1221/ASG_3OOP_Algortihms (link as printed in the assignment). Checked 31/12: its README asks each student to add a folder, and there is one so far, with a simulator, the contract schema (same content as ours), sample requests and results. There is no shared benchmark set.

**Risks**
The known risks are in `stp.md` section 6.

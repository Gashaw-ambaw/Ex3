# Scope of Work (SOW)

Agreement before the code: what is delivered, by when, and what is not.

## 1. Objectives
Ex3 of Introduction to Software Engineering (Ariel University): design and build an end-to-end smart elevator allocation system. In a multi-story building, a passenger enters a source and a destination floor and the system assigns an elevator at once, without knowing future requests (an online problem). The objective is to minimize the total time of all requests, from the call until the doors open at the destination.

The system has three parts:
- a PC simulator with a GUI, driven by a time-based request list and a seed for reproducible runs;
- a separate allocation algorithm that talks to the simulator only through the class JSON contract;
- the same algorithm on an ESP32 connected to the simulator by BLE or WiFi (best effort, see section 2).

## 2. Deliverables
| # | Assignment item | Deliverable |
|---|---|---|
| 1 | Repo | This GitHub repo |
| 2 | Optimization problem | `docs/srs.md` |
| 3 | High-level design | `docs/sdd.md` |
| 4 | Low-level design | `docs/edd.md`, class stubs in `src/elevator_sim/model/` |
| 5 | Allocation method | `docs/edd.md`, `src/elevator_sim/allocation/`: Nearest (required), then one smarter method (a target, chosen in `edd.md`) |
| 6 | Simulation parameters (JSON) | `docs/contract/` (agreed in class), `config/example.config.json` |
| 7 | Request list and generator | `data/requests_sample.csv`, `src/elevator_sim/formats/generator.py` |
| 8 | Simulation and GUI | `src/elevator_sim/sim/`, `src/elevator_sim/gui/` |
| 9 | Testing strategy | `docs/stp.md`, `docs/std.md`, `tests/` |
| 10 | Output format | `output.csv` as in contract section 12, `src/elevator_sim/formats/output.py` |
| 11 | ESP32 | `firmware/esp32/`, `src/elevator_sim/comm/`. **Best effort**, only after the lecturer's guidance. Minimum: the ESP32 receives a Request and returns a Response over BLE or WiFi |
| 12 | Conclusion | `docs/results.md` |

## 3. In and out of scope
**In scope:** one building per run; single-passenger requests allocated online; virtual time with speed-up; output as in the contract; a run with or without the GUI.

**Out of scope** (the first five were stated by the lecturer in the lectures)
- Shabbat elevators; only workdays.
- Optimizing the number of elevators (it is given in the configuration).
- Buttons inside the cabin (the destination cannot change after boarding).
- Identifying passengers or the weight of each passenger.
- More than one building, and 3D.
- Out-of-service elevators (the contract has no field for it).
- Learning-based allocation.

## 4. Milestones
All dates are ESTIMATE; submission is 31/12 (estimate). ESP32 depends on the lecturer's guidance.

| Phase | Result | Date |
|---|---|---|
| P0 Setup | Repo, contract, skeleton | 4-5/12 |
| P1 SOW | Scope agreed | 5/12 |
| P2 SRS and use cases | Requirements and optimization problem | 6-8/12 |
| P3 SDD | Architecture | 9-10/12 |
| P4 EDD | Classes, motion model, allocation methods | 11-14/12 |
| P5 API | Message flow | 15/12 |
| P6 STP and STD | Test plan; design closed | 16/12 |
| P7 Code | Simulator, allocators, GUI | 17-25/12 |
| P8 Results | Runs and comparison | 26-28/12 |
| P9 Close | Final README, submission | 29-31/12 |

## 5. Acceptance criteria
**DRAFT.** Refined after the SRS. The exact tests are in `std.md`.
1. The simulator reads `requests.csv` and writes `output.csv` in the contract format.
2. The same configuration and the same seed give exactly the same output. Random values are drawn only in the simulator.
3. A configuration or a request that breaks the contract (schema or the section 13 rules) is rejected.
4. A GUI exists, and the simulator also runs without it.

## 6. Assumptions and roles
**Roles:** the student develops the whole project; the lecturer approved the class contract, gives the ESP32 guidance and accepts the deliverables.

**Assumptions and risks**
- Item 11 needs an ESP32 board and the lecturer's guidance; neither is available yet.
- The class contract may change; any change is recorded in the project documents.

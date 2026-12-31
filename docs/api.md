# API Documentation

How a component calls another. The messages are defined in `docs/contract/CONTRACT.md`; section 4 shows one example of each. Status: final (31/12/2026). IDs: `CMP-nn` in `sdd.md`, `FR-xx`, `NFR-xx`, `Q-n` in `srs.md`, `D1`.. in `decisions.md`. Classes and formulas: `edd.md`.

## 1. Messages
| ID | Message | Contract | From -> to | When |
|---|---|---|---|---|
| MSG-01 | `SimulationConfig` | 4 | Simulator -> Allocator | Once, before the first request |
| MSG-02 | `ElevatorState` | 8 | Simulator -> Allocator | Before each Request (section 2) |
| MSG-03 | `Request` | 9 | Simulator -> Allocator | At its `time_s`, never earlier (FR-07) |
| MSG-04 | `Response` | 10 | Allocator -> Simulator | Once per Request |

The Simulator fills `persons` in MSG-02 and not `load_kg` (both are optional in contract 8). The allocator must also work without `persons`: then it counts passengers from the Responses it gave. `persons` counts a passenger from their PICKUP until their DROPOFF, so it includes those still boarding and not those leaving.

**`queue` in MSG-02** is the result of `plan_stops` (`edd.md` section 3). The current floor leaves the queue when the doors are fully open: everyone waiting then in the elevator's direction, including calls that arrived while the doors were opening, boards at this stop. It returns as the first item only if another stop there is planned, for a call that arrived later (while boarding or closing, D17). This is our reading of contract 8.

## 2. Order (Q-4 closed, D11)
1. MSG-01, once.
2. For each Request, at its time: MSG-02 for **every** elevator, in configuration order, then MSG-03, then the allocator returns MSG-04.
3. Requests with the same time are sent in `request_id` order (contract 11). The id is a string, so the order is text order: `R10` comes before `R2` (Q-6).
4. A repeated request after a full elevator (FR-17) is sent as MSG-03 at the moment the doors are fully open, with the same steps. Its id is `R5-2`, then `R5-3`: our rule, not in the contract (Q-1).

Why: the order depends only on virtual time, so it is the same on every run (NFR-01) and does not depend on real time. NFR-02 measures only the allocator's computing time.

## 3. Python interface (D12)
```
init(config: SimulationConfig) -> None
allocate(request: Request, states: list[ElevatorState]) -> Response
```
Any object with these two methods is an allocator (no base class). `NearestAllocator`, `ScanEtaAllocator`, `InsertionAllocator` and the Link (CMP-07) have it. The Simulator does not know which one it has (D9). The objects are the immutable classes of `model`. A test sends each message through JSON and back and checks it against the schema (sdd section 3).

## 4. Transport
- PC: an in-process call (D9).
- ESP32: the Link sends each call as one line of JSON, over TCP port 3333 (WiFi) or over USB (D23). The content of `init`, `allocate` and `response` is the contract messages; the envelope around them is ours. A line from the board starts with `@EX3 `; any other line is a debug print.

| PC sends | Board answers |
|---|---|
| `ping` with a token, until the board is ready (10 s at most) | `pong` or `busy`, with the same token |
| `init` with MSG-01 | `ready` |
| `allocate` with MSG-02 for every elevator, and MSG-03 | `response` with MSG-04 and `compute_ms` |
| `bye` at the end of the run | nothing |
| `wifi` (used by `install.py --show-ip`) | `wifi` with the state and the IP address |
| any line with a problem | `error` with a text |

- With the Link, virtual time waits until the Response arrives, so a slow link does not change the results (the lecturer proposed one process and a simple queue, key points section 5).

**One run at a time on the board.** The first connection that sends any message except `wifi` and `bye` owns the board, over USB or WiFi; the PC starts with `ping`. Another connection gets `busy`, and its program stops at once with "the board is busy with another run"; the first run is not affected. The board is free again after `bye` (the end of a run), when the WiFi connection drops, or when the board loses the network. Over WiFi the PC sends an empty line every 5 s, also while a run is paused in the window, so a paused run keeps the board; after 15 s of silence the PC is gone and the board is free. Limit: the board cannot see that a USB program was killed by force; a new USB run takes over, but WiFi gets `busy` until then or until a reset.

Why: the allocator remembers its earlier choices, so two runs at the same time would mix.

**Examples.** From a run of the sample file (`data/requests_sample.csv`), with the board's `server.py` running on the PC, so `compute_ms` is not the board's time. `...` marks parts left out here. `busy`, `error` and `wifi` were asked for separately, and the IP address is made up.
```
PC:    {"type": "ping", "token": "1798730752461247500"}
Board: @EX3 {"type": "pong", "token": "1798730752461247500"}

PC:    {"type":"init","config":{"seed":42,"building":{"name":"Ariel Tower","floors":[-2,-1,0,...,20],"elevators":[{"id":"E1","floors":[-2,-1,0,...,20],"initial_floor":0,"max_persons":13,"door_open_s":2.0,...},...],...}}}
Board: @EX3 {"type": "ready"}

PC:    {"type":"allocate","states":[{"elevator_id":"E1","time_s":12.4,"floor":2,"queue":[12,-2,7],"persons":1},{"elevator_id":"E2","time_s":12.4,"floor":12,"queue":[15,0],"persons":0}],"request":{"request_id":"R4","time_s":12.4,"src":3,"dst":18}}
Board: @EX3 {"type": "response", "response": {"request_id": "R4", "elevator_id": "E1"}, "compute_ms": 0.1442}

PC:    {"type":"bye"}
(no answer)

A ping while another run holds the board:
Board: @EX3 {"type": "busy", "token": "7"}

An allocate before init:
Board: @EX3 {"type": "error", "text": "ValueError('allocate before init')"}

PC:    {"type":"wifi"}
Board: @EX3 {"type": "wifi", "state": "connected", "ip": "192.168.1.20"}
```

## 5. Timing
- NFR-02 (answer in at most 0.5 s, estimate) is measured in the **Simulator**: it times each `allocate` call (`time.perf_counter`) and prints the mean, the maximum and the number of calls above 0.5 s next to the Metrics summary. Metrics reads `output.csv` and `requests.csv`, which have no computing times. It is not enforced on a PC.
- With the Link, the measured time includes the link, and the mean and the longest computing time on the board (`compute_ms`) are printed too; the times are in `results.md`.

## 6. Errors
| Case | What happens |
|---|---|
| Response names an elevator that does not stop at `src` and `dst` | The run stops with an error (FR-08, contract 13 rule 8) |
| Response with another `request_id`, or no Response | The run stops with an error |
| The allocator raises an error | The run stops with an error that names the request |
| Link: no answer in 10 s, or the connection is lost | The run stops with an error and writes no output. It never switches to the PC algorithm, so a result never looks as if the board made it when it did not |
| Link: a line that the board cannot read (not JSON, or bytes that are not UTF-8) | The board answers `error` and goes on, over USB and over WiFi. If this happens during a run, the run stops with an error, and the next run works without a reset |

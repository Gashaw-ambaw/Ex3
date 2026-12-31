# Decisions

Settled decisions only, two lines each (what and why). Only architecture, design, scope and success-measure decisions go here; small and medium ones stay in the document they belong to. Every contract change is a decision. Open questions go to `srs.md`, section 7.

## Log
- D1. ESP32 (assignment item 11) is required, in a minimal version: the simulator stays on the PC and sends a request; the board runs Insertion and returns the elevator.
  Why: the lecturer gave this guidance in class (6/12 and 9/12).
- D2. Learning-based allocation is out of scope; Nearest first, then one smarter method (D21).
  Why: small time budget; the lecturer asked for a simple method first.
- D3. The objective is the sum of total times (`DROPOFF - ASSIGN`) only. No soft cap on the wait; the maximum wait is reported.
  Why: the assignment asks to minimize the sum.
- D4. Capacity is a constraint: the allocator does not assign a request to an elevator expected to be full on arrival. If all suitable elevators are expected to be full, one is chosen anyway. `max_weight_kg` is information only.
  Why: the lecturer said weight is not estimated per person, and `max_persons` already gives the count.
- D5. The output is one row per passenger per event; a stop is derived from the rows.
  Why: it gives each passenger's times without lists inside cells; the contract was approved by the lecturer.
- D6. A passenger's boarding time depends only on the seed and the `request_id`, not on the order of boarding.
  Why: two allocators on the same seed then see the same random times, so the comparison is fair.
- D7. An elevator serves the stops ahead in its direction before turning back, and picks up on the way only passengers going that way.
  Why: the Response names only the elevator, so the simulator needs one fixed rule for the stop order.
- D8. Seven components: Generator, Loader, Simulator, Allocator, Metrics, GUI, Link. `model` is a shared package, not a component; the output writer stays in the Simulator.
  Why: each component has its own users or a reason to be replaced alone.
- D9. The Simulator and the Allocator talk in one process with immutable contract objects; a test sends each message through JSON. The Link looks like an Allocator to the Simulator.
  Why: simplest way that still shows the contract is enough (NFR-04), and the Simulator does not care where the algorithm runs.
- D10. The GUI watches the live run through a read-only snapshot of the Simulator.
  Why: `output.csv` has no positions between stops, and FR-14 asks for an update as time runs.
- D11. The Simulator sends the ElevatorState of every elevator, in configuration order, just before each Request.
  Why: the order depends only on virtual time, so runs repeat exactly (NFR-01); NFR-02 then measures computing time only. Closes Q-4.
- D12. The Allocator interface is `init(config)` and `allocate(request, states) -> Response`, by duck typing, with no base class.
  Why: the simplest form; the Link and the board code can offer the same calls (NFR-04). The abstract `Allocator` in the skeleton is replaced in P7.1.
- D13. The clock jumps from event to event, each time to the earliest next event of the requests and the elevators; the speed-up only sets the pace of the GUI.
  Why: `output.csv` then does not depend on a time step or on the GUI (NFR-01). A deliberate difference from the lecturer's `t = t + dt` example.
- D14. The Simulator and the Allocator each keep their own copy of the motion formulas and the stop-order rule (D7); a test compares them.
  Why: the Allocator may not import the Simulator (NFR-04), so the duplication is on purpose.
- D15. FR-11 is checked by an assert on S1, a small hand-built scenario; the generated scenarios S2 and S3 are P8 measurements, reported as they are.
  Why: an assert on a generated scenario may fail on an unlucky seed; S1 is deterministic.
- D16. The stop order is recomputed from riders and waiting passengers (`plan_stops`), not inserted into a list of floors.
  Why: a floor list loses the direction and can leave a passenger waiting forever.
- D17. Boarding is fixed when the doors are fully open; a later call going the same way gets another stop there; a full elevator does not reopen.
  Why: PICKUP stays "the doors opened" (contract 12), and there is no loop at one instant.
- D18. The allocator advances its own model to the request time; `ElevatorState` corrects it.
  Why: the queue holds floors, not passengers, so only a missing floor proves anything.
- D19. The generator draws peak-shaped patterns (`morning`, `lunch`, `evening`, `day`): 80% of the calls follow the pattern and 20% are random; 80% of the entrance trips use the lobby.
  Why: the lecturer asks for realistic patterns; the numbers are our choice, because we have no data.
- D20. In the cost of Insertion, a passenger left behind calls again in the same elevator.
  Why: their delay is counted without an invented penalty.
- D21. Insertion is the smarter allocator (FR-11); Nearest stays as the baseline.
  Why: a smaller sum of total times in 199 of 200 measured pairs of runs (`results.md`).
- D22. The window asks the Simulator to advance to the time it shows; a run without the GUI is the same loop with no limit.
  Why: one loop for both, so the GUI cannot change `output.csv` (NFR-01).
- D23. The board runs MicroPython at 240 MHz with the same `allocation/` files; the link is USB first, then WiFi, with the same JSON lines.
  Why: one source for the algorithm; on the board all measured choices equal the PC's, and over USB the worst time for `evening` 100 was 118 ms with the link and 101 ms without it (31/12). The limits: `results.md`.
- D24. Out-of-service elevators are out of scope (Q-2).
  Why: `ElevatorState` in the class contract has no field for it.
- D25. SCAN-ETA (SCAN stop order with an ETA choice) is a second competitor; Insertion stays the smarter allocator.
  Why: Nearest is simple on purpose; Insertion had a smaller sum than SCAN-ETA in 173 of 200 pairs.

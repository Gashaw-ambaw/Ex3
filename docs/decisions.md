# Decisions

Settled decisions only, two lines each (what and why). Only architecture, design, scope and success-measure decisions go here; small and medium ones stay in the document they belong to. Every contract change is a decision. Open questions go to `srs.md`, section 7.

## Log
- D1. ESP32 is best effort, only after the lecturer's guidance.
  Why: the lecturer called it the small part and said to wait for his guidance.
- D2. Learning-based allocation is out of scope; Nearest first, one smarter method is a target.
  Why: small time budget; the lecturer asked for a simple method first.
- D3. The objective is the sum of total times (`DROPOFF - ASSIGN`) only; maximum wait is reported. A soft cap on the wait is decided in P8.
  Why: KISS, and the contract defines this metric; the lecturer allows other objectives only if defined formally.
- D4. Capacity is a constraint: the allocator does not assign a request to an elevator expected to be full on arrival. If all suitable elevators are expected to be full, one is chosen anyway. `max_weight_kg` is information only.
  Why: the lecturer said weight is not estimated per person, and `max_persons` already gives the count.
- D5. The output is one row per passenger per event; a stop is derived from the rows.
  Why: it gives each passenger's times without lists inside cells; the contract was approved by the lecturer.
- D6. A passenger's boarding time depends only on the seed and the `request_id`, not on the order of boarding.
  Why: two allocators on the same seed then see the same random times, so the comparison is fair.
- D7. An elevator serves the stops ahead in its direction before turning back, and picks up on the way only passengers going that way.
  Why: the Response names only the elevator, so the simulator needs one fixed rule for the stop order.

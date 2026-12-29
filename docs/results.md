# Results

## Summary
Short description of the results (assignment item 12).

## Experiments
Scenarios, allocation methods compared, total time per method (MEASURED).

**Nearest baseline on the sample file** (MEASURED 29/12/2026, P7 step 1b, before the "expected full" check). Input: `config/example.config.json` and `data/requests_sample.csv`. Output: `data/baseline/nearest_sample_output.csv`.

| Method | Sum of total times (s) | Mean wait (s) | Maximum wait (s) |
|---|---|---|---|
| Nearest | 288.11 | 32.23 | 70.41 (R4) |

To compare with Insertion: R5 (11 to 0, called at 20.00). Nearest chose E1, at about 8.75 on its way up, 38.01 s in total. E2 stood at 15 with open doors, about to go down to 0 past floor 11.

**Preliminary: Nearest before and after "expected full" (D4)** (MEASURED 29/12/2026, P7 step 2b). The final comparison will be repeated in P8 with the real generator (CMP-01).

How the runs were made: a temporary script, not in the repository. Two equal elevators (E1 starts at 0, E2 at 6), floors 0 to 12, speed, doors and boarding time as in contract 12. 40 passengers a run, with random gaps (exponential, mean 4 s or 10 s). "Mixed": random `src` and `dst`. "Lobby": about 80% of the calls start at floor 0. Capacity 2, 4 or 8 persons. Seeds 0 to 59 for each row, so 720 runs for each version, on the same requests.

| Traffic | Capacity | Mean gap (s) | Retries before | Retries after | Mean total time before (s) | Mean total time after (s) |
|---|---|---|---|---|---|---|
| Mixed | 2 | 4 | 1721 | 1284 | 159.01 | 140.62 |
| Mixed | 2 | 10 | 525 | 263 | 78.84 | 67.42 |
| Mixed | 4 | 4 | 373 | 230 | 112.31 | 106.09 |
| Mixed | 4 | 10 | 47 | 27 | 62.16 | 61.05 |
| Mixed | 8 | 4 | 31 | 24 | 100.33 | 99.42 |
| Mixed | 8 | 10 | 5 | 4 | 60.76 | 60.67 |
| Lobby | 2 | 4 | 6672 | 4683 | 207.19 | 159.77 |
| Lobby | 2 | 10 | 3059 | 1131 | 115.25 | 71.92 |
| Lobby | 4 | 4 | 1972 | 1222 | 131.93 | 107.34 |
| Lobby | 4 | 10 | 518 | 68 | 71.39 | 54.19 |
| Lobby | 8 | 4 | 382 | 86 | 100.90 | 85.93 |
| Lobby | 8 | 10 | 43 | 2 | 61.85 | 58.02 |

- The sum of total times was better in 496 runs, worse in 40 and the same in 184.
- The gain gets smaller as the elevators get larger. With 8 persons it is under 1% in mixed traffic, and 6% to 15% in lobby traffic.
- The run forward of the model found about 70% of the elevators that were really full at pickup (2958 of 4237). This does not count elevators that were already full at `src`.

**Preliminary: Nearest on each generated pattern** (MEASURED 29/12/2026, P7 step 3). **One seed only** (42, from `config/example.config.json`), so these numbers are an example and not a conclusion. To be repeated in P8.

| Pattern | Requests | Served by E1 | Served by E2 | Only E1 possible | Retries | Mean total time (s) | Mean wait (s) | Maximum wait (s) |
|---|---|---|---|---|---|---|---|---|
| `morning` | 100 | 88 | 12 | 61 | 2 | 119.3 | 69.3 | 255.7 |
| `lunch` | 100 | 78 | 22 | 66 | 0 | 104.0 | 65.4 | 241.2 |
| `evening` | 100 | 83 | 17 | 55 | 0 | 130.2 | 87.5 | 257.7 |
| `day` | 300 | 265 | 35 | 183 | 34 | 146.6 | 93.9 | 821.3 (R238) |

**Example "R238": the longest wait in `day`.** To repeat it (seed 42 is in the configuration; `PYTHONPATH` as in the README; on macOS `.venv/bin/python`). In step 5, run the second command again with `--allocator insertion`.

```
.venv/Scripts/python -m elevator_sim.formats.generator --config config/example.config.json --pattern day --count 300 --out out/day300.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests out/day300.csv --allocator nearest --out out/day300_nearest.csv
```

R238 goes from 2 to 0 and calls at 4467.16. E2 does not stop at 2, so only E1 can serve this passenger.

| Time (s) | Id | Event (all E1) |
|---|---|---|
| 4467.16 | R238 | ASSIGN |
| 4694.40 | R238 | E1 arrives with 13 of 13, nobody boards. Calls again as R238-2 |
| 4900.66 | R238-2 | The same. Calls again as R238-3 |
| 5113.95 | R238-3 | The same. Calls again as R238-4 |
| 5288.48 | R238-4 | PICKUP, before everyone else who waits there (wait 821.32) |
| 5309.16 | R238-4 | DROPOFF (total 842.00) |

Why, from the trace of the run:
- **Load:** 40 of the 63 calls during the wait could use only E1.
- **E1 fills from the top:** on the way down it takes the high floors first (D7). At the three failed stops, 35 of the 39 passengers in the cabin had called after R238.
- **Nearest hardly uses E2:** 12 of these 39 could have used E2, which stopped only 3 times during the wait. This is what to compare with Insertion.
- Nobody passed R238 at floor 2 itself.

## Conclusions
What worked, what did not, what is left.

## Known limitations
- In a lobby rush the doors may open and close several times, until the elevator is full (`edd.md` section 3, D17).
- **A repeat request can lose its place (Q-1).** Boarding follows the order of assignment, and a repeat is a new assignment, so someone who called later can board first. It happened only under overload: with 300 requests in 30 minutes (seed 42), 72 of 338 failed boardings in `morning`, 22 of 254 in `lunch` and 44 of 656 in `evening`. It did not happen in the four runs of the table above (0 of 36).
- **Low floors may wait long on the way down,** because the elevator fills on the high floors first (example "R238"). A soft cap on the wait is decided in P8 (D3).

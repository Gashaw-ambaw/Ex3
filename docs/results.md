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

## Conclusions
What worked, what did not, what is left.

## Known limitations
- In a lobby rush the doors may open and close several times, until the elevator is full (`edd.md` section 3, D17).

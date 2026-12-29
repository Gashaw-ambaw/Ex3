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

## Conclusions
What worked, what did not, what is left.

## Known limitations
- In a lobby rush the doors may open and close several times, until the elevator is full (`edd.md` section 3, D17).

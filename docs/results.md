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

**Example "R238": the longest wait in `day`.** To repeat it (seed 42 is in the configuration; `PYTHONPATH` as in the README; on macOS `.venv/bin/python`). For Insertion, run the second command again with `--allocator insertion`.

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

**Nearest and Insertion** (MEASURED 29/12/2026, P7 step 5). Made with `python -m elevator_sim.compare`, 10 seeds: 42 and 1 to 9, chosen before the runs. Both methods get the same requests. Each value is the mean of 10 runs, except "Better" (runs with a smaller sum) and "Retries" (all 10 runs together).

"Places" is `max_persons` of E1/E2: 13/20 is `config/example.config.json`, 4/4 is a copy of it with only this change, so that elevators are often full.

| Pattern | Requests | Places | Mean total, Nearest (s) | Mean total, Insertion (s) | Better | Longest wait, Nearest (s) | Longest wait, Insertion (s) | Retries, Nearest | Retries, Insertion |
|---|---|---|---|---|---|---|---|---|---|
| `morning` | 100 | 13/20 | 123.55 | 67.58 | 10 of 10 | 250.79 | 122.45 | 41 | 0 |
| `lunch` | 100 | 13/20 | 110.85 | 76.21 | 10 of 10 | 265.69 | 186.76 | 1 | 0 |
| `evening` | 100 | 13/20 | 163.78 | 76.86 | 10 of 10 | 552.22 | 171.47 | 138 | 3 |
| `day` | 300 | 13/20 | 126.49 | 72.20 | 10 of 10 | 538.33 | 185.70 | 138 | 0 |
| `morning` | 100 | 4/4 | 126.12 | 96.65 | 10 of 10 | 471.65 | 308.46 | 536 | 319 |
| `lunch` | 100 | 4/4 | 153.88 | 89.70 | 10 of 10 | 769.59 | 399.47 | 333 | 90 |
| `evening` | 100 | 4/4 | 422.59 | 139.38 | 10 of 10 | 1590.59 | 730.79 | 2259 | 542 |
| `day` | 300 | 4/4 | 223.56 | 111.32 | 10 of 10 | 1487.25 | 765.10 | 2869 | 1015 |
| `morning` | 300 | 13/20 | 377.77 | 316.98 | 10 of 10 | 1727.84 | 1562.89 | 3579 | 2868 |
| `lunch` | 300 | 13/20 | 420.43 | 274.35 | 10 of 10 | 1782.00 | 1287.21 | 2105 | 1037 |
| `evening` | 300 | 13/20 | 651.41 | 370.01 | 10 of 10 | 2287.63 | 1709.28 | 7062 | 3599 |
| `morning` | 20 | 13/20 | 44.54 | 37.52 | 10 of 10 | 57.91 | 43.29 | 0 | 0 |
| `lunch` | 20 | 13/20 | 39.23 | 33.63 | 8 of 10 | 54.64 | 40.24 | 0 | 0 |
| `evening` | 20 | 13/20 | 47.70 | 39.34 | 9 of 10 | 76.28 | 48.34 | 0 | 0 |
| `day` | 20 | 13/20 | 37.55 | 33.46 | 10 of 10 | 36.24 | 30.85 | 0 | 0 |

- **Sample file:** the sum goes from 288.11 to 252.67 s, and the maximum wait from 70.41 to 54.72 s.
- **Example "R238":** the wait goes from 821.32 to 163.71 s, with no repeat request. E2 serves 111 of the 300 passengers instead of 35.

**The trade-off: a smaller total, but not for everyone.** Insertion minimizes the sum of total times (D3), so it may delay one passenger to save more time for the others. The same passenger in the same run, compared with Nearest:

| Runs | Passengers who arrive later with Insertion | Worst case |
|---|---|---|
| 100 requests, 13/20 places (`morning`, `lunch`, `evening`) | 17% to 27% | 183.05 s later (`lunch`, seed 7, R60) |
| `day`, 300 requests, 13/20 places | 22% | 176.18 s later (seed 8, R44) |
| 4/4 places, all four patterns | 15% to 26% | 1264.88 s later (`evening`, seed 3, R16) |
| 300 requests in 30 minutes, 13/20 places | 21% to 38% | 1741.09 s later (`evening`, seed 8, R38) |
| 20 requests, 13/20 places | 6% to 13% | 75.46 s later (`morning`, seed 4, R19) |

The worst case of all runs is 1741.09 s, under heavy load. The other passengers arrive earlier or at the same time.

**Where Insertion is worse:**
- One run of 150 has a larger sum: `lunch`, 20 requests, seed 5 (7.35 s more, 1.1%). In two runs the sum is the same.
- Two runs have a longer maximum wait, both with 20 requests: `morning` seed 4 (25.71 s more) and `day` seed 5 (4.58 s more).
- In the sample file the mean ride is a little longer (25.98 instead of 25.39 s), and R3 arrives 7.74 s later.
- Under heavy load the longest waits stay very long with both methods. A soft cap is decided in P8 (D3).

**Experiment: Insertion without the "expected full" filter (D4).** A temporary script, not in the repository, on the same requests. The filter changes something only when elevators are often full.

| Pattern | Requests | Places | Mean total with the filter (s) | Without (s) | Without is better / worse / same (runs) |
|---|---|---|---|---|---|
| `morning` | 100 | 4/4 | 96.65 | 94.67 | 3 / 0 / 7 |
| `lunch` | 100 | 4/4 | 89.70 | 89.35 | 2 / 0 / 8 |
| `evening` | 100 | 4/4 | 139.38 | 136.32 | 2 / 1 / 7 |
| `day` | 300 | 4/4 | 111.32 | 108.95 | 6 / 0 / 4 |
| `evening` | 300 | 13/20 | 370.01 | 364.99 | 5 / 0 / 5 |

In the other ten rows of the first table the results are the same in every run. The filter stays (D4).

**Insertion on the ESP32** (MEASURED 30/12/2026, ESP32-S3-Zero, MicroPython at 240 MHz, seed 42). `output.csv` is byte-identical to the PC run over USB and over WiFi, for the sample file and for `evening` with 100 requests. Time per request, with the link, `evening` 100, 3 runs for each link:

| Link | Requests | Mean (ms) | Worst (ms) |
|---|---|---|---|
| WiFi (phone hotspot) | 300 | 60 | 168 |
| USB | 300 | 55 | 115 |

Note: one USB run of `evening` 100, right after WiFi was turned off on the PC, took 11.3 s; the run in the test before it took 6.5 s. Its output was identical. Four later runs, in normal conditions, took 7.3 to 8.4 s. The WiFi-off case was not repeated, and the cause is unknown.

## Conclusions
What worked, what did not, what is left.

- **ESP32:** the same algorithm files run on the board and give the same output. With 100 passengers every measured answer came in under 0.5 s.

## Known limitations
- In a lobby rush the doors may open and close several times, until the elevator is full (`edd.md` section 3, D17).
- **A repeat request can lose its place (Q-1).** Boarding follows the order of assignment, and a repeat is a new assignment, so someone who called later can board first. It happened only under overload: with 300 requests in 30 minutes (seed 42), 72 of 338 failed boardings in `morning`, 22 of 254 in `lunch` and 44 of 656 in `evening`. It did not happen in the four runs of the table above (0 of 36).
- **Low floors may wait long on the way down,** because the elevator fills on the high floors first (example "R238"). A soft cap on the wait is decided in P8 (D3).
- **Insertion gets slow when very many passengers wait** (MEASURED 29/12/2026, one PC). The longest `allocate` was 25.5 ms with 300 `evening` requests (seed 42), 125 ms with 400, and 303 ms with 400 calls at the same second. More calls than that may pass the 0.5 s of NFR-02. Why: `edd.md` section 3.
- **On the board, extreme load is too slow for NFR-02** (MEASURED 30/12/2026). `evening` with 300 requests, first 223 requests only: computing time 254 ms on average and 769 ms at worst, 32 of them above 0.5 s. The choices were the same as on the PC.
- **The window fits about 5 elevators** on a screen 1536 pixels wide. With more it is wider than the screen, and it cannot be resized. From 4 elevators, waiting passengers are shown as a number without figures. The run and `output.csv` do not depend on this.

# Results
Short description of the results (assignment item 12). All numbers are MEASURED. Simulated times are the same on every computer; computing times are not.

## Summary
We compared three allocators on the same requests: Nearest, which chooses the nearest elevator that is not expected to be full; SCAN-ETA, which chooses the elevator that opens its doors for the passenger first; and Insertion, which chooses the elevator where the sum of all total times grows the least. The test was 5 buildings, 4 traffic patterns and 10 seeds, so 200 pairs of runs. Against Nearest, Insertion had a smaller sum in 199 of the 200 pairs, and its mean total time was 15% to 67% smaller, depending on the building and the pattern. The price is that 11.5% to 35.9% of the passengers arrive later than with Nearest, because Insertion minimizes the sum, as the assignment asks, and not the time of each passenger. Against SCAN-ETA, Insertion had a smaller sum in 173 of 200 pairs. On very small cases, Insertion was about 8% above the best fixed plan with our stop order, on average. The same algorithm also runs on the ESP32 board.

## Experiment
| Building (`config/<name>.config.json`) | What it tests |
|---|---|
| `example` | The contract example: floors -2 to 20, two elevators; E2 stops only at 0 and 10 to 20 |
| `low` | Floors 0 to 5, a small elevator and a slow, large one |
| `identical` | Floors 0 to 12, two equal elevators, so ties are common |
| `tall` | Floors -2 to 30, four elevators, two of them for a zone |
| `small_cars` | `example` with 4 persons in each elevator, for a heavy load |

- The values of the buildings are our choice (`example` is from the contract). `low`, `identical` and `tall` were fixed before we compared the sums of the allocators on them.
- 100 requests in 30 minutes for `morning`, `lunch` and `evening`; 300 in 90 minutes for `day` (D19). Seeds 42 and 1 to 9.
- `std.md` section 4: S2 is `example` with `morning`, S3 is `example` with `day`. S1, the small scenario by hand, gives 98.97 s with Nearest and 52.15 s with Insertion (sum of total times).

To repeat, for each building (`PYTHONPATH` as in the README). Each folder gets `table.csv` (every run) and `summary.csv` (the numbers below):
```
.venv/Scripts/python -m elevator_sim.compare --config config/low.config.json --seeds 42 1 2 3 4 5 6 7 8 9 --patterns morning lunch evening --count 100 --out out/p8/low/peaks
.venv/Scripts/python -m elevator_sim.compare --config config/low.config.json --seeds 42 1 2 3 4 5 6 7 8 9 --patterns day --count 300 --out out/p8/low/day
```
Without `--allocators` these commands run all three allocators. The numbers of Nearest and Insertion do not change.

## Nearest and Insertion
Each pair is Nearest / Insertion, in seconds, a mean of 10 runs. "Longest wait" is the longest wait of each run. The mean total time is the sum of total times (the objective, D3) divided by the number of passengers.

| Building | Pattern | Mean total | Mean wait | Longest wait | Smaller sum | Arrive later | Latest by (s) |
|---|---|---|---|---|---|---|---|
| `example` | `morning` | 123.55 / 67.58 | 71.03 / 36.04 | 250.79 / 122.45 | 10 of 10 | 18.90% | 127.29 |
| `example` | `lunch` | 110.85 / 76.21 | 70.37 / 46.54 | 265.69 / 186.76 | 10 of 10 | 27.20% | 183.05 |
| `example` | `evening` | 163.78 / 76.86 | 109.58 / 45.49 | 552.22 / 171.47 | 10 of 10 | 16.60% | 118.22 |
| `example` | `day` | 126.49 / 72.20 | 78.67 / 41.33 | 538.33 / 185.70 | 10 of 10 | 22.20% | 176.18 |
| `low` | `morning` | 43.51 / 32.49 | 18.09 / 13.41 | 76.70 / 49.26 | 10 of 10 | 28.20% | 51.82 |
| `low` | `lunch` | 37.48 / 31.75 | 17.32 / 13.64 | 78.86 / 49.76 | 9 of 10 | 35.90% | 46.48 |
| `low` | `evening` | 42.81 / 34.19 | 22.38 / 16.41 | 80.34 / 51.11 | 10 of 10 | 29.20% | 53.14 |
| `low` | `day` | 43.17 / 33.07 | 20.59 / 14.39 | 91.91 / 63.47 | 10 of 10 | 27.93% | 73.87 |
| `identical` | `morning` | 58.15 / 37.27 | 27.61 / 15.68 | 97.00 / 57.45 | 10 of 10 | 23.10% | 57.00 |
| `identical` | `lunch` | 48.14 / 37.91 | 25.22 / 18.01 | 107.54 / 69.81 | 10 of 10 | 31.70% | 65.76 |
| `identical` | `evening` | 58.98 / 40.94 | 32.81 / 20.79 | 107.82 / 68.96 | 10 of 10 | 24.30% | 69.11 |
| `identical` | `day` | 55.09 / 40.61 | 28.36 / 19.37 | 125.53 / 78.99 | 10 of 10 | 28.87% | 85.20 |
| `tall` | `morning` | 80.05 / 44.13 | 39.47 / 19.44 | 167.73 / 78.03 | 10 of 10 | 17.10% | 63.69 |
| `tall` | `lunch` | 63.51 / 41.39 | 34.71 / 18.50 | 161.35 / 86.57 | 10 of 10 | 28.00% | 95.64 |
| `tall` | `evening` | 95.86 / 47.05 | 55.75 / 22.87 | 174.16 / 85.86 | 10 of 10 | 11.50% | 61.76 |
| `tall` | `day` | 83.48 / 45.72 | 45.69 / 21.08 | 229.91 / 101.08 | 10 of 10 | 20.83% | 80.80 |
| `small_cars` | `morning` | 126.12 / 96.65 | 94.35 / 67.53 | 471.65 / 308.46 | 10 of 10 | 25.90% | 377.19 |
| `small_cars` | `lunch` | 153.88 / 89.70 | 118.53 / 60.61 | 769.59 / 399.47 | 10 of 10 | 25.40% | 464.97 |
| `small_cars` | `evening` | 422.59 / 139.38 | 372.58 / 106.00 | 1590.59 / 730.79 | 10 of 10 | 14.50% | 1264.88 |
| `small_cars` | `day` | 223.56 / 111.32 | 184.38 / 80.67 | 1487.25 / 765.10 | 10 of 10 | 22.77% | 721.17 |

**"Arrive later"** compares the same passenger in the same run (building, pattern, seed):
- A passenger is one `request_id` of `requests.csv`. A passenger who had to call again (`R5`, then `R5-2`) is still one passenger.
- The arrival is that passenger's DROPOFF, also when it came after a repeated call. The total time counts from the first call.
- "Later" is an arrival with Insertion that is at least 0.01 s (the step of `output.csv`) after the arrival with Nearest.
- The percent is of all passengers. "Latest by" is the longest delay of one passenger in the 10 runs.

**Where Insertion is worse:**
- One run of 200 has a larger sum: `low`, `lunch`, seed 7: 3405.72 instead of 3307.34 s (3.0% more).
- One run has a longer longest wait: `identical`, `evening`, seed 5: 112.81 instead of 107.30 s.
- The longest delay of one passenger in the 200 pairs is 1264.88 s (`small_cars`, `evening`).

**Other loads on `example`** (10 seeds). With 20 requests Insertion had a smaller sum in 37 of 40 runs, the same in 2, and a larger one in 1 (`lunch`, seed 5, 7.35 s more). With 300 requests in 30 minutes (`morning`, `lunch`, `evening`) it had a smaller sum in 30 of 30, but the longest waits stay very long: 1287 to 1709 s on average, and one passenger arrived 1741.09 s later than with Nearest (`evening`). To repeat:
```
.venv/Scripts/python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 3 4 5 6 7 8 9 --count 20 --out out/p8/light
.venv/Scripts/python -m elevator_sim.compare --config config/example.config.json --seeds 42 1 2 3 4 5 6 7 8 9 --patterns morning lunch evening --count 300 --out out/p8/heavy
```

**Sample file** (`data/requests_sample.csv`, `example`; the Nearest output is saved in `data/baseline/`). The sum goes from 288.11 to 252.67 s and the maximum wait from 70.41 to 54.72 s, but the mean ride is a little longer (25.98 instead of 25.39 s). To repeat:
```
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator nearest --out out/sample_nearest.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator insertion --out out/sample_insertion.csv
```

**Computing time** (one PC, nothing else running, the commands of the table with `--allocators insertion` and another `--out`). The longest `allocate` of Insertion in the 200 runs was 7.9 ms (`small_cars`, `evening`, seed 2), far below the 0.5 s of NFR-02. To repeat for this building and pattern:
```
.venv/Scripts/python -m elevator_sim.compare --config config/small_cars.config.json --seeds 42 1 2 3 4 5 6 7 8 9 --patterns evening --count 100 --allocators insertion --out out/p8/time
```

**Insertion on the ESP32** (ESP32-S3-Zero, MicroPython at 240 MHz, seed 42). `output.csv` is byte-identical to the PC run: over USB for `evening` 100 and 300 on `example` and for all four patterns on `identical` (31/12/2026), and over USB and WiFi for the sample file and `evening` 100 (30/12/2026). Time per call for `evening` with 100 requests on `example`, 3 runs for each link (300 calls), MEASURED:

| Link | Date | Mean with the link (ms) | Worst with the link (ms) | Mean on the board (ms) | Worst on the board (ms) |
|---|---|---|---|---|---|
| USB | 31/12/2026 | 57 | 118 | 40 | 101 |
| WiFi (phone hotspot) | 30/12/2026 | 60 | 168 | - | - |
| WiFi (phone hotspot), 7 runs (700 calls) | 02/01/2027 | 107 | 1883 | - | 103 |

The rows are from different days, so they are not a comparison of the links. On 31/12 the PC could not reach the board over WiFi.

**Over WiFi, single calls can take more than 0.5 s.** On 02/01/2027 it happened in 6 of 700 calls, in 5 of the 7 runs. The board computed for at most 103 ms, so the delay is in the link. The output was still byte-identical. Over USB on the same day no call was above 0.5 s (2 runs, 200 calls, worst 117 ms).

**The board times of 30/12 and 31/12, here and in "Known limitations", were measured before the server fix of 31/12** (bytes that are not UTF-8, `std.md` TC-57). After the fix the output was compared again over USB, for all the runs above, and is still byte-identical. On 02/01/2027 the fixed version also ran over WiFi: the sample file and `evening` 100, byte-identical.

To repeat (`--count 300` for the extreme load in "Known limitations"; for WiFi use `--board wifi:<IP>`; for `identical` change the building and the pattern). The last line prints `True` if the board and the PC gave the same bytes:
```
.venv/Scripts/python -m elevator_sim.formats.generator --config config/example.config.json --pattern evening --count 100 --out out/evening100.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator esp32 --board usb:COM8 --out out/evening100_esp32.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests out/evening100.csv --allocator insertion --out out/evening100_pc.csv
.venv/Scripts/python -c "import filecmp; print(filecmp.cmp('out/evening100_esp32.csv', 'out/evening100_pc.csv', shallow=False))"
```

## SCAN-ETA and Insertion
SCAN-ETA is a stronger competitor than Nearest (`edd.md` section 3). The same 200 pairs; mean total time in seconds, a mean of the 4 patterns:

| Building | Nearest | SCAN-ETA | Insertion | SCAN-ETA against Insertion | Insertion has the smaller sum |
|---|---|---|---|---|---|
| `example` | 131.17 | 80.65 | 73.21 | +10.31% | 36 of 40 |
| `low` | 41.74 | 33.85 | 32.88 | +2.99% | 30 of 40 |
| `identical` | 55.09 | 40.81 | 39.18 | +4.21% | 32 of 40 |
| `tall` | 80.73 | 48.20 | 44.57 | +8.04% | 38 of 40 |
| `small_cars` | 231.54 | 130.45 | 109.26 | +17.56% | 37 of 40 |

- The percent is the mean of the 4 patterns, each compared with Insertion. Over all 20 buildings and patterns it is +8.62%.
- SCAN-ETA was better on average in one case: `low`, `evening`, by 0.87%.
- Against Nearest, SCAN-ETA had a smaller sum in 199 of 200 pairs.

To compare directly with Insertion, add `--allocators insertion scan_eta` and another `--out` to the commands in "Experiment".

**A change that did not help.** We also tried a price on a longer route in Insertion: the added time, plus a price for each second by which the elevator finishes later. The price is `k` x (passengers assigned and not yet delivered) / (number of elevators). We ran `k` = 0.1, 0.25, 0.5 and 1.0, 200 pairs for each, seeds 100-109; the code and the tables are not in the repo. The result: the best one (`k` = 0.25) was only 0.24% better on average, with a smaller sum in 94 of 200 pairs, below the 2% and 120 pairs that we required in advance, so Insertion stays unchanged. We also read about other methods and did not build them: a penalty for each extra stop ([Barney 2014](https://liftescalatorlibrary.org/paper_indexing/papers/00000073.pdf)) looked too weak at our load in four of the five buildings (an estimate, not measured; in `small_cars` it was larger, and the part of the paper that we read has no measured gain). Learning, a free stop order ([KONE 2016](https://sal.aalto.fi/publications/pdf-files/ejor2016_public.pdf)) and a later assignment do not fit our contract or scope.

## Gap to the best plan
On very small cases we tried every plan (one elevator for each passenger) and took the smallest sum. There are 75 cases: 5 buildings, `morning`, `lunch` and `evening`, seeds 100 to 104. Each case is the 12 middle requests of 100. Mean gap / largest gap above the best plan:

| Building | Nearest | SCAN-ETA | Insertion |
|---|---|---|---|
| `example` | 39.56% / 140.23% | 15.11% / 47.03% | 3.59% / 18.54% |
| `low` | 45.73% / 85.58% | 16.97% / 37.72% | 10.66% / 23.62% |
| `identical` | 45.52% / 79.88% | 15.83% / 26.64% | 8.27% / 20.12% |
| `tall` | 63.43% / 195.68% | 18.09% / 66.06% | 10.96% / 24.50% |
| `small_cars` | 38.16% / 84.70% | 19.27% / 68.49% | 4.94% / 18.54% |
| all | 46.48% / 195.68% | 17.05% / 68.49% | 7.68% / 24.50% |

Insertion reached the best plan in 17 of 75 cases, SCAN-ETA in 11 and Nearest in 4.

**Limits of this comparison:**
- Only 12 passengers. The gap with 100 passengers is not known.
- Each case starts with empty elevators at their start floors, although its 12 requests come from the busy middle of the 100.
- The best plan knows all the future calls. An online method does not, so a gap of 0 is not a realistic target.
- It is the best only among fixed plans with the stop order of our Simulator (D7). Another stop order may give a smaller sum.
- `example` and `small_cars` have few plans (2 to 512), because E2 does not stop at every floor.
- `small_cars` is `example` with fewer places, and 11 of its 15 cases give the same best sum and the same Insertion sum, so "all" counts them twice (without them Insertion is 8.16%). In the best plan a passenger left behind stays with the same elevator; an allocator may choose another one.

To repeat, with the row "all" (16.5 minutes, almost all for `tall`, `morning`):
```
.venv/Scripts/python -m elevator_sim.gap --configs config/example.config.json config/low.config.json config/identical.config.json config/tall.config.json config/small_cars.config.json --seeds 100 101 102 103 104 --patterns morning lunch evening --size 12 --out out/gap/all.csv
```

## Conclusions
- **Insertion is better than Nearest on the sum, in every building and pattern on average.** It had a smaller sum in 199 of 200 pairs. The gain was smallest in the low building (15% to 25%) and largest with 4-person elevators in the evening (67%).
- **Insertion is also better than SCAN-ETA, by less.** It had a smaller sum in 173 of 200 pairs. The mean total time of SCAN-ETA was 8.62% larger on average.
- **It does not always win.** In one run (`low`, `lunch`, seed 7) its sum was 3.0% larger.
- **Not every passenger gains.** Insertion minimizes the sum, as the assignment asks, and not the time of each passenger, so it may delay one passenger to save more time for the others. The worst delay in the 200 pairs was 1264.88 s, about 21 minutes.
- **Under a heavy load some passengers still wait long.** With 4-person elevators the longest wait was 765 s on average in `day` and 731 s in `evening`. There is no soft cap on the wait (D3).
- **Why the gain differs: a likely explanation, not measured.** Nearest ignores the stops an elevator already has, so it probably loses most when many calls go to an elevator that is already busy. In the low building the trips are short, so a poor choice costs less.
- **ESP32:** the same algorithm files run on the board and give the same output. With `evening` 100 every measured answer came in under 0.5 s; with `evening` 300 about half of them did not (see "Known limitations").
- **What these results do not show:** that Insertion is the best method. We compared it with two other methods, and with the best plan only on cases of 12 passengers, on buildings and traffic that we made ourselves.

## Known limitations
- In a lobby rush the doors may open and close several times, until the elevator is full (`edd.md` section 3, D17).
- **A repeat request can lose its place (Q-1).** Boarding follows the order of assignment, and a repeat is a new assignment, so someone who called later can board first.
- **One passenger can wait very long.** Example: R238 in `day`, 300 requests, seed 42, `example`, from floor 2 to 0. With Nearest the elevator arrives full three times, and the wait is 821.32 s. With Insertion it is 163.71 s, with no repeat. To repeat:
```
.venv/Scripts/python -m elevator_sim.formats.generator --config config/example.config.json --pattern day --count 300 --out out/day300.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests out/day300.csv --allocator nearest --out out/day300_nearest.csv
.venv/Scripts/python -m elevator_sim --config config/example.config.json --requests out/day300.csv --allocator insertion --out out/day300_insertion.csv
```
- **The effect of the "expected full" check (D4) was not measured in a reproducible way,** so these results do not say how much it helps.
- **Insertion gets slow when very many passengers wait.** The longest `allocate` in 3 repeated runs was 31.1 ms with 300 `evening` requests in 30 minutes and 86.2 ms with 400 (`example`, seed 42, one PC with a low load). Many more calls may pass the 0.5 s of NFR-02. Why: `edd.md` section 3. To repeat (300 or 400):
```
.venv/Scripts/python -m elevator_sim.compare --config config/example.config.json --seeds 42 --patterns evening --count 400 --allocators insertion --out out/p8/slow400
```
- **On the board, extreme load is too slow for NFR-02** (MEASURED 31/12/2026, USB). `evening` with 300 requests, seed 42, 629 calls with the repeats: 692 ms per call on average and 1864 ms at worst, 327 calls above 0.5 s. Almost all of it is computing time on the board (675 ms on average, 1845 ms at worst). The output is byte-identical to the PC run.
- **The board was about 11% slower on 31/12 than on 30/12, cause not verified.** In the first 223 calls of the same run, the computing time was 254 ms on average and 769 ms at worst on 30/12, and 284 and 856 ms on 31/12. Both come from one-time test scripts, not from a command here.
- **One slow USB run.** A run of `evening` 100 took 11.3 s, seen once on 30/12/2026: same output, cause unknown, not reproduced.
- **The window may be wider than the screen** in a building with many elevators, and it cannot be resized. From 4 elevators, waiting passengers are shown as a number without figures. The run and `output.csv` do not depend on this.
- **A stop of a full elevator may have no row of its own.** If nobody boards or leaves, `output.csv` has only the ASSIGN of the repeated request, and it may name another elevator (`srs.md` section 3).
- **The board computes with 32-bit floats,** and the PC with 64-bit. The choices were the same up to a virtual time of about 5238 s. For much longer runs they may differ; not checked.
- **A very large building does not work over WiFi.** The board closes the connection on a message above 16 KB. The configuration of `tall` is about 1.7 KB, but 30 elevators with 100 floors each need about 20 KB. USB has no such limit in our code.
- **Three rare problems, known and not fixed:**
  - A Ctrl+C byte, or an endless line, on USB may stop the board's server until a reset. From reading the code; not tested on the board.
  - An id with an emoji may come back changed from the board, and then the run stops with an error. Not tested on the board.
  - If the printed text goes to a file and an elevator id has letters that the system's code page does not have, the program ends with an error instead of the summary. `output.csv` is already written.

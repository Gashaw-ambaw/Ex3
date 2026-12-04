# Ex3 – Smart Elevator Allocation System

A building has several elevators. Passengers enter their destination floor before boarding (destination dispatch).
For each call, an online allocation algorithm picks one elevator at once, without knowledge of future calls.
The goal is to minimize the total time of all requests (from the call until the doors open at the destination).
A PC simulator replays time-based requests and talks to the algorithm only through the shared contract
(`docs/contract/CONTRACT.md`). Later the algorithm also runs on an ESP32.

**Status: skeleton** (no logic yet).

`config/example.config.json` is a copy of `docs/contract/example.config.json`. If the contract changes, update the copy too.

## Documents
`docs/`: `sow.md`, `srs.md`, `use_cases.md`, `sdd.md`, `edd.md`, `api.md` (messages: `docs/contract/`), `stp.md`, `std.md`, `tools_report.md`, `decisions.md`, `results.md`. AI use is logged in `AI_USAGE.md`.

## Run the tests

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest jsonschema
.\.venv\Scripts\python -m pytest -q
```

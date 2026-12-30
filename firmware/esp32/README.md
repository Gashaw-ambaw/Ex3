# The allocator on the ESP32 board
The board runs Insertion, and the simulator stays on the PC (D1, D23). Tested on an ESP32-S3-Zero with MicroPython v1.29.0 (`ESP32_GENERIC_S3`).

| File | What |
|---|---|
| `main.py` | Runs when the board starts: 240 MHz, then the server |
| `server.py` | One JSON line in, one JSON line out |
| `model/` | The contract's data classes without `dataclasses` |
| `install.py` | Runs on the PC: copies these files and `src/elevator_sim/allocation/` to the board |

From the repo folder, with `PYTHONPATH` set as in the main README (on macOS: `.venv/bin/python`, and a port like `/dev/cu.usbmodem1101`):
```
.venv\Scripts\python -m pip install pyserial mpremote
.venv\Scripts\python firmware/esp32/install.py --port COM8
.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator esp32 --board usb:COM8
```
Run `install.py` again after every change in `allocation/` or here. The board's files with the same names are replaced.

"The board is not ready": check the port (`python -m serial.tools.list_ports`), close any other program that uses it, and unplug and plug in the board.

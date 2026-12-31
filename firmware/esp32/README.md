# The allocator on the ESP32 board
The board runs Insertion, and the simulator stays on the PC (D1, D23). Tested on an ESP32-S3-Zero with MicroPython v1.29.0 (`ESP32_GENERIC_S3`).

| File | What |
|---|---|
| `main.py` | Runs when the board starts: 240 MHz, then the server |
| `server.py` | One JSON line in, one JSON line out; one run at a time |
| `wifi.py` | Joins the network and answers over TCP port 3333, next to USB |
| `model/` | The contract's data classes without `dataclasses` |
| `install.py` | Runs on the PC: copies these files, and the files of `src/elevator_sim/allocation/` that Insertion needs, to the board |

**Only once, on a new board: install MicroPython.** Download `ESP32_GENERIC_S3` v1.29.0 from [micropython.org](https://micropython.org/download/ESP32_GENERIC_S3/). **The first command erases everything on the board.** If the board does not answer, unplug it, hold BOOT, plug it in and release; the port number can change. (These steps were not run again from this page.)
```
.venv\Scripts\python -m pip install esptool
.venv\Scripts\python -m esptool --port COM8 erase-flash
.venv\Scripts\python -m esptool --port COM8 write-flash 0 ESP32_GENERIC_S3-20260824-v1.29.0.bin
```

**Then, and after every change of the code.** From the repo folder, with `PYTHONPATH` set as in the main README (on macOS: `.venv/bin/python`, and a port like `/dev/cu.usbmodem1101`):
```
.venv\Scripts\python -m pip install pyserial mpremote
.venv\Scripts\python firmware/esp32/install.py --port COM8
.venv\Scripts\python -m elevator_sim --config config/example.config.json --requests data/requests_sample.csv --allocator esp32 --board usb:COM8
```
## WiFi
USB also works when there is no network. For a phone hotspot, choose 2.4 GHz (iPhone: "Maximize Compatibility"), and connect the PC to the same hotspot.
1. Write `local/wifi.json` (git-ignored): `{"ssid": "...", "password": "..."}`. The board keeps it as plain text.
2. With the board on USB, copy the file and ask for the address (it can change):
```
.venv\Scripts\python firmware/esp32/install.py --port COM8 --wifi local/wifi.json
.venv\Scripts\python firmware/esp32/install.py --port COM8 --show-ip
```
3. Run as above with `--board wifi:<IP>`. The board now needs only power, not the PC's USB.

`--show-ip` shows the address, or why there is none. It never shows the network's name or password.

## Notes
Run `install.py` again after every change in `allocation/` or here. The board's files with the same names are replaced.

"The board is not ready" on USB: check the port (`python -m serial.tools.list_ports`), close any other program that uses it, and unplug and plug in the board.

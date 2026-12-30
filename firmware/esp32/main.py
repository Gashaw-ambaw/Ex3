"""Runs by itself when the board starts: full CPU speed (the default is 160 MHz), WiFi in a thread, then USB."""
import _thread

import machine

from server import Server, serve
from wifi import Wifi

machine.freq(240000000)
wifi = Wifi()
server = Server(wifi.status)
_thread.stack_size(16 * 1024)  # Insertion also runs in the WiFi thread, and the default is too small for it
_thread.start_new_thread(wifi.run, (server,))
serve(server)

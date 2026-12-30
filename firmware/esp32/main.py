"""Runs by itself when the board starts: full CPU speed (the default is 160 MHz), then the server."""
import machine

from server import serve

machine.freq(240000000)
serve()

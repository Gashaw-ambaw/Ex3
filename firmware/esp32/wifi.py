"""WiFi on the board: joins the network of wifi.json, and gives the lines of each TCP connection to the server.

It runs in its own thread and never prints, so it cannot disturb USB. The name and password are never sent.
"""
import json
import select
import socket
import time

import network

PORT = 3333
MAX_CLIENTS = 4  # more are closed at once, so they cannot use up the sockets of the run
MAX_LINE = 16384  # the longest message is about 1 KB; an endless line must not fill the memory
SILENT_S = 15  # the PC sends an empty line every 5 s, also while a run is paused; a silent one is gone
RETRY_S = 1
SEND_S = 2


class Wifi:
    """The connection to the network, and the TCP server."""

    def __init__(self):
        self.state = "connecting"  # used while the network interface is not on
        self.wlan = None

    def status(self):
        """The state in words, and the IP address or None."""
        if self.wlan is None:
            return {"state": self.state, "ip": None}
        if self.wlan.isconnected():
            return {"state": "connected", "ip": self.wlan.ifconfig()[0]}
        code = self.wlan.status()
        words = {
            network.STAT_CONNECTING: "connecting",
            network.STAT_NO_AP_FOUND: "network not found",
            network.STAT_WRONG_PASSWORD: "wrong password",
        }
        return {"state": words.get(code, "not connected (code " + str(code) + ")"), "ip": None}

    def run(self, server):
        """Serve as long as the board is on. MicroPython itself joins the network again after it was lost."""
        try:
            with open("wifi.json") as file:
                data = json.load(file)
            name, password = data["ssid"], data["password"]
        except OSError:
            self.state = "no wifi.json on the board"
            return
        except Exception:
            self.state = "wifi.json is not valid"
            return
        try:
            wlan = network.WLAN(network.STA_IF)
            wlan.active(True)
            wlan.config(pm=wlan.PM_NONE)  # no power saving: it makes the answers slow
            wlan.connect(name, password)
        except Exception as error:
            self.state = "WiFi failed: " + type(error).__name__  # not its text: it could hold the name
            return
        self.wlan = wlan
        while True:
            if wlan.isconnected():
                try:
                    self._serve(server)
                except Exception:  # a problem of the network must not end the thread
                    pass
            time.sleep(RETRY_S)

    def _serve(self, server):
        """Answer all connections until the network is lost."""
        listener = socket.socket()
        clients = []  # a list of [socket, the start of a line, when it last sent something], in the order they came
        try:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("0.0.0.0", PORT))
            listener.listen(MAX_CLIENTS)
            while self.wlan.isconnected():
                ready = select.select([listener] + [client[0] for client in clients], [], [], 1)[0]
                for client in list(clients):
                    try:
                        if client[0] in ready:
                            self._read(server, client)
                        elif time.time() - client[2] > SILENT_S:
                            raise OSError("silent")
                    except Exception:  # it ends only this connection
                        clients.remove(client)
                        server.release(client[0])
                        client[0].close()
                if listener in ready:
                    self._accept(listener, clients)
        finally:
            for client in clients:
                server.release(client[0])
                client[0].close()
            listener.close()

    def _accept(self, listener, clients):
        """Take a new connection."""
        try:
            connection = listener.accept()[0]
        except OSError:
            return
        if len(clients) >= MAX_CLIENTS:
            connection.close()
            return
        try:
            connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # send small messages at once
            connection.settimeout(SEND_S)
        except OSError:  # it is gone already
            connection.close()
            return
        clients.append([connection, b"", time.time()])

    def _read(self, server, client):
        """Read what has arrived and answer the full lines. OSError: the connection has ended."""
        part = client[0].recv(1024)
        if not part:
            raise OSError("closed")
        client[1] += part
        client[2] = time.time()
        while b"\n" in client[1]:
            line, client[1] = client[1].split(b"\n", 1)
            if line.strip():
                answer = server.answer(line, client[0])
                if answer:
                    client[0].sendall(answer.encode())
        if len(client[1]) > MAX_LINE:
            raise OSError("the line is too long")

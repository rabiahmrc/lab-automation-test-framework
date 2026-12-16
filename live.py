"""Start the interactive simulator on this computer with python live.py."""

import json
from copy import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from lab_simulator import LiquidHandler


COMMANDS = {
    "Initialize": LiquidHandler.initialize,
    "Pick Up Tip": LiquidHandler.pick_up_tip,
    "Aspirate": LiquidHandler.aspirate,
    "Dispense": LiquidHandler.dispense,
    "Eject Tip": LiquidHandler.eject_tip,
    "Emergency Stop": LiquidHandler.emergency_stop,
    "Simulate Hardware Error": LiquidHandler.simulate_hardware_error,
    "Reset": LiquidHandler.reset,
}


class Session:
    """One local simulator shared by the browser tabs connected to this process."""

    def __init__(self):
        self.handler = LiquidHandler()
        self.drawn = self.delivered = self.version = 0
        self.station = "Reset"

    def snapshot(self) -> dict:
        return {
            "state": self.handler.state, "has_tip": self.handler.has_tip,
            "volume_ul": self.handler.volume_ul, "capacity": self.handler.capacity_ul,
            "drawn": self.drawn, "delivered": self.delivered,
            "station": self.station, "version": self.version,
        }

    def execute(self, command: str, version: int, volume=None, preview=False) -> dict:
        if command not in COMMANDS:
            raise ValueError("Unknown command.")
        if version != self.version and command != "Emergency Stop":
            raise RuntimeError("The simulator changed. Review the current state and try again.")

        # Validate before animating. Only the second request commits the operation.
        handler = copy(self.handler) if preview else self.handler
        if command in ("Aspirate", "Dispense"):
            COMMANDS[command](handler, volume)
        else:
            COMMANDS[command](handler)
        if preview:
            return self.snapshot()

        if command == "Aspirate":
            self.drawn += volume
        elif command == "Dispense":
            self.delivered += volume
        elif command == "Reset":
            self.drawn = self.delivered = 0
        if command in ("Pick Up Tip", "Aspirate", "Dispense", "Eject Tip", "Reset"):
            self.station = command
        self.version += 1
        return self.snapshot()


class LiveHandler(BaseHTTPRequestHandler):
    def send_body(self, body: bytes, content_type: str, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            template = (root / "live.html").read_text(encoding="utf-8")
            scene = (root / "scene.html").read_text(encoding="utf-8")
            self.send_body(template.replace("<!--SCENE-->", scene).encode(), "text/html")
        elif self.path == "/state":
            with lock:
                state = session.snapshot()
            self.send_body(json.dumps(state).encode(), "application/json")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/command":
            return self.send_error(404)
        if (self.headers.get("Origin") != origin
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not isinstance(data.get("command"), str):
                raise ValueError
        except ValueError:
            return self.send_error(400)

        with lock:
            try:
                state = session.execute(
                    data["command"], data.get("version"),
                    data.get("volume"), data.get("preview") is True,
                )
            except (ValueError, TypeError, RuntimeError) as error:
                state = {**session.snapshot(), "error": str(error)}
        self.send_body(json.dumps(state).encode(), "application/json", 409 if "error" in state else 200)


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    session = Session()
    lock = Lock()
    with ThreadingHTTPServer(("127.0.0.1", 8765), LiveHandler) as server:
        origin = "http://127.0.0.1:8765"
        print(f"Open {origin} in your browser. Press Ctrl+C here to stop.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

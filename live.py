"""Start the interactive simulator on this computer with python live.py."""

import json
from copy import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

from lab_simulator import LiquidHandler


COMMANDS = {
    "Initialize": LiquidHandler.initialize,
    "Move Arm": LiquidHandler.move_arm,
    "Pick Up Plate": LiquidHandler.pick_up_plate,
    "Place Plate": LiquidHandler.place_plate,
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

    def snapshot(self) -> dict:
        return {
            **self.handler.get_system_status(), "capacity": self.handler.capacity_ul,
            "drawn": self.drawn, "delivered": self.delivered,
            "version": self.version,
        }

    def execute(self, command: str, version: int, volume=None, preview=False,
                station=None, well="A") -> dict:
        if command not in COMMANDS:
            raise ValueError("Unknown command.")
        if version != self.version and command != "Emergency Stop":
            raise RuntimeError("The simulator changed. Review the current state and try again.")

        # Validate before animating. Only the second request commits the operation.
        handler = copy(self.handler) if preview else self.handler
        if command == "Aspirate":
            handler.aspirate(volume)
        elif command == "Dispense":
            handler.dispense(volume, well)
        elif command in ("Move Arm", "Place Plate"):
            COMMANDS[command](handler, station)
        else:
            COMMANDS[command](handler)
        if preview:
            return {**self.snapshot(), "planned": handler.get_system_status()}

        if command == "Aspirate":
            self.drawn += volume
        elif command == "Dispense":
            self.delivered += volume
        elif command == "Reset":
            self.drawn = self.delivered = 0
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
                    data["command"], data.get("version"), volume=data.get("volume"),
                    preview=data.get("preview") is True, station=data.get("station"),
                    well=data.get("well", "A"),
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

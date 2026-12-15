"""Robot Framework keywords for the in-memory liquid handler."""

from robot.api.deco import library

from lab_simulator import LiquidHandler


# Robot exposes inherited methods such as pick_up_tip as "Pick Up Tip".
@library(scope="TEST", auto_keywords=True)
class LiquidHandlerLibrary(LiquidHandler):
    """Expose the simulator's public methods on a fresh instance per test."""

    def get_system_status(self) -> dict:
        """Return a snapshot so tests can inspect state without changing the simulator."""
        return {
            "state": self.state,
            "has_tip": self.has_tip,
            "volume_ul": self.volume_ul,
        }

"""Robot Framework keywords for the in-memory liquid handler."""

from robot.api.deco import library

from lab_simulator import LiquidHandler


# Robot exposes inherited methods such as pick_up_tip as "Pick Up Tip".
@library(scope="TEST", auto_keywords=True)
class LiquidHandlerLibrary(LiquidHandler):
    """Expose the simulator's public methods on a fresh instance per test."""

    def well_should_contain(self, well: str, expected_ul: int) -> None:
        """Check the amount on the plate in either station or during transport."""
        actual = self.wells[well]
        if actual != expected_ul:
            raise AssertionError(f"Well {well} contains {actual} µL, expected {expected_ul} µL.")

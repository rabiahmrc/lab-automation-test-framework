"""In-memory simulation of a single pipette. Volumes are whole microlitres."""


def _validate_volume(value: int, name: str) -> None:
    # Python treats booleans as integers, but they are not valid volumes.
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a whole number of microlitres.")
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


class LiquidHandler:
    """Track system state, tip attachment and the liquid held in the tip."""

    def __init__(self, capacity_ul: int = 200) -> None:
        _validate_volume(capacity_ul, "Capacity")
        self.capacity_ul = capacity_ul
        self.reset()

    def reset(self) -> None:
        """Clear the simulation, including any fault, and require initialization."""
        self.state = "uninitialized"
        self.has_tip = False
        self.volume_ul = 0

    def initialize(self) -> None:
        # A stop or fault must be cleared with reset before initialization.
        if self.state != "uninitialized":
            raise RuntimeError(f"Cannot initialize while system is {self.state}.")
        self.state = "ready"

    def pick_up_tip(self) -> None:
        self._require_ready()
        if self.has_tip:
            raise RuntimeError("A tip is already attached.")
        self.has_tip = True

    def eject_tip(self) -> None:
        self._require_ready(tip_required=True)
        if self.volume_ul:
            raise RuntimeError("Cannot eject a tip containing liquid.")
        self.has_tip = False

    def aspirate(self, volume_ul: int) -> None:
        self._require_ready(tip_required=True)
        _validate_volume(volume_ul, "Volume")
        if self.volume_ul + volume_ul > self.capacity_ul:
            raise ValueError("Aspiration would exceed pipette capacity.")
        self.volume_ul += volume_ul

    def dispense(self, volume_ul: int) -> None:
        self._require_ready(tip_required=True)
        _validate_volume(volume_ul, "Volume")
        if volume_ul > self.volume_ul:
            raise ValueError("Cannot dispense more liquid than the tip contains.")
        self.volume_ul -= volume_ul

    def emergency_stop(self) -> None:
        """Block operations until reset, preserving the tip and its contents."""
        self.state = "stopped"

    def simulate_hardware_error(self) -> None:
        """Put a ready system into a persistent fault state on demand."""
        self._require_ready()
        self.state = "faulted"

    def _require_ready(self, *, tip_required: bool = False) -> None:
        # Report a stop or fault first, even when the tip is missing.
        if self.state == "uninitialized":
            raise RuntimeError("Initialize the system first.")
        if self.state == "stopped":
            raise RuntimeError("Emergency stop active. Reset required.")
        if self.state == "faulted":
            raise RuntimeError("Simulated hardware error. Reset required.")
        if tip_required and not self.has_tip:
            raise RuntimeError("No tip attached.")

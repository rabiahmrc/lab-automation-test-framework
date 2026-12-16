"""In-memory workcell with a plate gripper and an independent pipette."""


WELL_CAPACITY_UL = 200


def _validate_volume(value: int, name: str) -> None:
    # Python treats booleans as integers, but they are not valid volumes.
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be a whole number of microlitres.")
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


class LiquidHandler:
    """Track the two devices and one four-well plate. Volumes are whole microlitres."""

    def __init__(self, capacity_ul: int = 200) -> None:
        _validate_volume(capacity_ul, "Capacity")
        self.capacity_ul = capacity_ul
        self.reset()

    def reset(self) -> None:
        """Clear the simulation, including any fault, and require initialization."""
        self.state = "uninitialized"
        self.station = "home"
        self.arm_station = "home"
        self.plate_location = "plate station"
        self.wells = dict.fromkeys("ABCD", 0)
        self.last_well = None
        self.has_tip = False
        self.volume_ul = 0

    def initialize(self) -> None:
        # A stop or fault must be cleared with reset before initialization.
        if self.state != "uninitialized":
            raise RuntimeError(f"Cannot initialize while system is {self.state}.")
        self.state = "ready"

    def move_arm(self, station: str) -> None:
        """Move the gripper independently of the liquid handler."""
        self._require_ready()
        if station not in ("home", "plate station", "deck"):
            raise ValueError(f"Unknown station: {station}")
        self.arm_station = station

    def pick_up_plate(self) -> None:
        """Lift the plate from its current location."""
        self._require_ready()
        if self.plate_location == "gripper":
            raise RuntimeError("The gripper already holds the plate.")
        self.arm_station = self.plate_location
        self.plate_location = "gripper"

    def place_plate(self, destination: str) -> None:
        """Place the gripped plate, then park the arm clear of the deck."""
        self._require_ready()
        if self.plate_location != "gripper":
            raise RuntimeError("The gripper is empty.")
        if destination not in ("plate station", "deck"):
            raise ValueError(f"Unknown plate destination: {destination}")
        self.plate_location = destination
        self.arm_station = "home"

    def pick_up_tip(self) -> None:
        self._require_ready()
        if self.has_tip:
            raise RuntimeError("A tip is already attached.")
        self.station = "tip rack"
        self.has_tip = True

    def eject_tip(self) -> None:
        self._require_ready(tip_required=True)
        if self.volume_ul:
            raise RuntimeError("Cannot eject a tip containing liquid.")
        self.station = "tip waste"
        self.has_tip = False

    def aspirate(self, volume_ul: int) -> None:
        self._require_ready(tip_required=True)
        _validate_volume(volume_ul, "Volume")
        if self.volume_ul + volume_ul > self.capacity_ul:
            raise ValueError("Aspiration would exceed pipette capacity.")
        self.station = "source"
        self.volume_ul += volume_ul

    def dispense(self, volume_ul: int, well: str = "A") -> None:
        self._require_ready(tip_required=True)
        _validate_volume(volume_ul, "Volume")
        if volume_ul > self.volume_ul:
            raise ValueError("Cannot dispense more liquid than the tip contains.")
        if self.plate_location != "deck":
            raise RuntimeError("Load the plate onto the deck before dispensing.")
        if self.arm_station == "deck":
            raise RuntimeError("Move the arm clear of the deck before dispensing.")
        if well not in self.wells:
            raise ValueError(f"Unknown well: {well}")
        if self.wells[well] + volume_ul > WELL_CAPACITY_UL:
            raise ValueError(f"Well {well} would exceed capacity.")
        # Replace the mapping so previews and recorded snapshots stay independent.
        self.wells = {**self.wells, well: self.wells[well] + volume_ul}
        self.volume_ul -= volume_ul
        self.last_well = well
        self.station = "home"

    def get_system_status(self) -> dict:
        """Return a snapshot for the live controls and Robot Framework."""
        return {
            "state": self.state, "has_tip": self.has_tip, "volume_ul": self.volume_ul,
            "station": self.station, "arm_station": self.arm_station,
            "plate_location": self.plate_location, "wells": self.wells.copy(),
            "last_well": self.last_well, "well_capacity": WELL_CAPACITY_UL,
        }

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

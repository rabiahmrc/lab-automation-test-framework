"""Unit tests for the simulator's input validation and state changes."""

import pytest

from lab_simulator import LiquidHandler


@pytest.fixture
def ready_handler() -> LiquidHandler:
    handler = LiquidHandler(capacity_ul=10)
    handler.initialize()
    return handler


@pytest.fixture
def loaded_handler(ready_handler) -> LiquidHandler:
    # A half-full tip lets us check both overflow and overdraw.
    ready_handler.pick_up_tip()
    ready_handler.aspirate(5)
    return ready_handler


def test_default_handler_starts_empty_and_uninitialized():
    handler = LiquidHandler()

    assert handler.capacity_ul == 200
    assert handler.state == "uninitialized"
    assert not handler.has_tip
    assert handler.volume_ul == 0


def test_unknown_station_does_not_move_arm(loaded_handler):
    with pytest.raises(ValueError, match="Unknown station"):
        loaded_handler.move_arm("unknown")
    assert loaded_handler.arm_station == "home"
    assert loaded_handler.station == "source"
    assert loaded_handler.volume_ul == 5


@pytest.mark.parametrize(
    "interrupt", [LiquidHandler.emergency_stop, LiquidHandler.simulate_hardware_error]
)
def test_arm_cannot_move_until_reset_and_initialization(loaded_handler, interrupt):
    interrupt(loaded_handler)
    with pytest.raises(RuntimeError, match="Reset required"):
        loaded_handler.move_arm("deck")
    assert loaded_handler.arm_station == "home"
    assert loaded_handler.station == "source"

    loaded_handler.reset()
    assert loaded_handler.station == "home"
    with pytest.raises(RuntimeError, match="Initialize"):
        loaded_handler.move_arm("plate station")
    loaded_handler.initialize()
    loaded_handler.move_arm("plate station")
    assert loaded_handler.arm_station == "plate station"


@pytest.mark.parametrize(
    "capacity, error",
    [(0, ValueError), (-1, ValueError), (1.5, TypeError), (True, TypeError)],
)
def test_invalid_capacity_is_rejected(capacity, error):
    with pytest.raises(error, match="Capacity"):
        LiquidHandler(capacity_ul=capacity)


def test_pickup_requires_initialization():
    handler = LiquidHandler()

    with pytest.raises(RuntimeError, match="Initialize the system first"):
        handler.pick_up_tip()
    assert not handler.has_tip


def test_reinitializing_does_not_clear_a_loaded_tip(loaded_handler):
    with pytest.raises(RuntimeError, match="Cannot initialize"):
        loaded_handler.initialize()
    assert loaded_handler.has_tip
    assert loaded_handler.volume_ul == 5


@pytest.mark.parametrize(
    "trigger, expected_state",
    [
        (LiquidHandler.emergency_stop, "stopped"),
        (LiquidHandler.simulate_hardware_error, "faulted"),
    ],
)
def test_initialize_cannot_bypass_reset(ready_handler, trigger, expected_state):
    trigger(ready_handler)

    with pytest.raises(RuntimeError, match="Cannot initialize"):
        ready_handler.initialize()
    assert ready_handler.state == expected_state


def test_cannot_pick_up_a_second_tip(ready_handler):
    ready_handler.pick_up_tip()

    with pytest.raises(RuntimeError, match="already attached"):
        ready_handler.pick_up_tip()
    assert ready_handler.has_tip


def test_cannot_eject_a_loaded_tip(loaded_handler):
    with pytest.raises(RuntimeError, match="containing liquid"):
        loaded_handler.eject_tip()
    assert loaded_handler.has_tip
    assert loaded_handler.volume_ul == 5


def test_cannot_eject_a_missing_tip(ready_handler):
    with pytest.raises(RuntimeError, match="No tip attached"):
        ready_handler.eject_tip()


@pytest.mark.parametrize("operation", [LiquidHandler.aspirate, LiquidHandler.dispense])
def test_liquid_operations_require_a_tip(ready_handler, operation):
    with pytest.raises(RuntimeError, match="No tip attached"):
        operation(ready_handler, 1)
    assert ready_handler.volume_ul == 0


@pytest.mark.parametrize("operation", [LiquidHandler.aspirate, LiquidHandler.dispense])
@pytest.mark.parametrize(
    "volume, error",
    [
        (0, ValueError),
        (-1, ValueError),
        (1.5, TypeError),
        ("1", TypeError),
        (True, TypeError),
    ],
)
def test_invalid_volume_leaves_tip_unchanged(loaded_handler, operation, volume, error):
    with pytest.raises(error, match="Volume"):
        operation(loaded_handler, volume)
    assert loaded_handler.volume_ul == 5


def test_second_aspiration_can_fill_remaining_capacity_exactly(loaded_handler):
    loaded_handler.aspirate(5)
    assert loaded_handler.volume_ul == 10


def test_aspiration_accounts_for_liquid_already_in_tip(loaded_handler):
    # Six fits in an empty tip but exceeds the remaining capacity by one.
    with pytest.raises(ValueError, match="exceed pipette capacity"):
        loaded_handler.aspirate(6)
    assert loaded_handler.volume_ul == 5


def test_cannot_dispense_more_than_available(loaded_handler):
    with pytest.raises(ValueError, match="more liquid"):
        loaded_handler.dispense(6)
    assert loaded_handler.volume_ul == 5


def test_reset_clears_the_tip_but_keeps_custom_capacity(loaded_handler):
    loaded_handler.reset()

    assert loaded_handler.state == "uninitialized"
    assert not loaded_handler.has_tip
    assert loaded_handler.volume_ul == 0
    assert loaded_handler.capacity_ul == 10


def test_invalid_plate_moves_preserve_the_grip(ready_handler):
    with pytest.raises(RuntimeError, match="empty"):
        ready_handler.place_plate("deck")
    ready_handler.pick_up_plate()
    with pytest.raises(RuntimeError, match="already holds"):
        ready_handler.pick_up_plate()
    with pytest.raises(ValueError, match="Unknown plate destination"):
        ready_handler.place_plate("source")
    assert ready_handler.plate_location == "gripper"
    assert ready_handler.arm_station == "plate station"


def test_invalid_well_and_overflow_leave_plate_and_tip_unchanged():
    handler = LiquidHandler()
    handler.initialize()
    handler.pick_up_plate()
    handler.place_plate("deck")
    handler.pick_up_tip()
    handler.aspirate(200)
    handler.dispense(200, "B")
    handler.aspirate(1)
    before = handler.get_system_status()
    with pytest.raises(ValueError, match="Unknown well"):
        handler.dispense(1, "E")
    with pytest.raises(ValueError, match="exceed capacity"):
        handler.dispense(1, "B")
    assert handler.get_system_status() == before

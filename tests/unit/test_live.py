"""Verify the boundary between the live controls and the simulator."""

import pytest

from live import Session


@pytest.fixture
def session():
    live = Session()
    live.execute("Initialize", live.version)
    live.execute("Pick Up Plate", live.version)
    live.execute("Place Plate", live.version, station="deck")
    live.execute("Pick Up Tip", live.version)
    return live


def test_preview_validates_without_transferring(session):
    before = session.snapshot()
    preview = session.execute("Aspirate", session.version, 50, preview=True)
    assert preview["planned"]["station"] == "source"
    assert preview["station"] == "tip rack"
    with pytest.raises(ValueError, match="capacity"):
        session.execute("Aspirate", session.version, 201, preview=True)
    assert session.snapshot() == before


@pytest.mark.parametrize("interrupt", ["Emergency Stop", "Simulate Hardware Error"])
def test_interrupted_movement_cannot_commit_later(session, interrupt):
    session.execute("Aspirate", session.version, 60)
    pending = session.execute("Dispense", session.version, 25, preview=True)
    session.execute(interrupt, session.version)
    with pytest.raises(RuntimeError, match="changed"):
        session.execute("Dispense", pending["version"], 25)
    assert session.handler.volume_ul == 60
    assert session.delivered == 0


def test_duplicate_request_is_not_applied_twice(session):
    version = session.version
    session.execute("Aspirate", version, 50)
    with pytest.raises(RuntimeError, match="changed"):
        session.execute("Aspirate", version, 50)
    assert session.drawn == session.handler.volume_ul == 50


def test_reset_clears_vessel_counters(session):
    session.execute("Aspirate", session.version, 100)
    result = session.execute("Dispense", session.version, 40)
    assert (result["drawn"], result["delivered"], result["volume_ul"]) == (100, 40, 60)
    reset = session.execute("Reset", session.version)
    assert reset["drawn"] == reset["delivered"] == reset["volume_ul"] == 0
    assert reset["plate_location"] == "plate station"
    assert not any(reset["wells"].values())
    assert reset["station"] == "home"


def test_preview_and_cancel_manual_arm_move(session):
    preview = session.execute("Move Arm", session.version, station="deck", preview=True)
    assert preview["planned"]["arm_station"] == "deck"
    assert preview["station"] == "tip rack"
    session.execute("Emergency Stop", session.version)
    with pytest.raises(RuntimeError, match="changed"):
        session.execute("Move Arm", preview["version"], station="deck")
    assert session.handler.station == "tip rack"


def test_preview_does_not_fill_a_well(session):
    session.execute("Aspirate", session.version, 50)
    before = session.snapshot()
    preview = session.execute("Dispense", session.version, 30, well="C", preview=True)
    assert preview["planned"]["wells"]["C"] == 30
    assert session.snapshot() == before
    result = session.execute("Dispense", session.version, 30, well="C")
    assert result["wells"]["C"] == 30
    assert before["wells"]["C"] == 0

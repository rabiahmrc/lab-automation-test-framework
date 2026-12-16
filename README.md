# Lab Automation Test Framework

A Python proof of concept for testing a simulated laboratory workcell. A robotic arm moves a four-well plate between a storage station and a deck. A separate liquid handler picks up a tip, transfers simulated liquid into selected wells and ejects the tip.

Robot Framework tests complete workflows and recovery from failures. Pytest checks individual state changes and input validation. You can also operate the workcell in a browser or replay a recorded test run.

## Quick start

From the repository root, create a Python virtual environment and install the pinned dependencies. These commands use macOS or Linux.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python live.py
```

Open [the local simulator](http://127.0.0.1:8765/) and select **Run demo**. When the arm returns the plate, wells A and B should each contain 40 µL. Wells C and D should be empty.

To try a failure scenario, select **Reset**, start another demo and press **Stop** while the arm carries the plate. The arm should stop with the plate in its gripper. **Reset** clears the simulated contents and returns the plate to its station.

Press `Ctrl+C` in the terminal to stop the server.

## Run the tests

The tests use the Python simulator directly. The browser and live server can stay closed.

| What to run | Command |
| --- | --- |
| Pytest unit tests | `python -m pytest -q` |
| All Robot Framework scenarios | `python -m robot --outputdir reports/robot tests/robot` |
| Plate handoffs and recovery only | `python -m robot --include workcell --outputdir reports/workcell tests/robot` |
| All Robot Framework scenarios with visual replay | `python replay.py` |

After a full Robot Framework run, open `reports/robot/report.html` for the summary or `reports/robot/log.html` for individual keyword results. Running `replay.py` also creates `reports/robot/replay.html`. Open it in a browser to select a scenario, play it or step through the recorded commands.

## How it works

| Component | Responsibility |
| --- | --- |
| [Python simulator](lab_simulator.py) | Tracks the gripper, plate, wells and pipette. Rejects invalid commands, such as dispensing while the arm is over the deck. |
| [Robot Framework library](liquid_handler_library.py) | Exposes simulator methods as keywords and gives each test a fresh simulator instance. |
| [System tests](tests/robot/) | Exercise successful transfers, boundary conditions, emergency stops and simulated hardware faults. Shared keywords live in the [resource file](tests/robot/resources/liquid_handling.resource). |
| [Unit tests](tests/unit/) | Check validation, state preservation and how the live server handles duplicate or interrupted commands. |
| [Live server](live.py) and [replay recorder](replay.py) | Use the same [2D scene](scene.html) to display live commands or recorded test states. |

Start with [the workcell suite](tests/robot/workcell.robot) to see how Robot Framework checks that the plate returns with the correct volume in each well.

## Scope

The model uses one reusable plate, whole-microlitre volumes and illustrative motion. It runs entirely in software. Physical device control, motion calibration and hardware-in-the-loop testing are outside the scope of this proof of concept.

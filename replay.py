"""Run the Robot suites and build an offline animation of the recorded commands."""

import json
from pathlib import Path

import robot
from robot.api.interfaces import ListenerV3


class ReplayRecorder(ListenerV3):
    """Observe the test's own simulator, without executing any commands again."""

    def __init__(self) -> None:
        self.runs = []

    def start_test(self, data, result):
        self.runs.append({"name": data.name, "demo": "workcell-demo" in data.tags, "steps": []})

    def end_library_keyword(self, data, implementation, result):
        if result.owner != "liquid_handler_library" or result.name in ("Get System Status", "Well Should Contain"):
            return
        # Keep explicit resets in the test, but leave the last frame visible after teardown.
        if result.type == "TEARDOWN" or result.status not in ("PASS", "FAIL"):
            return
        handler = implementation.owner.instance
        self.runs[-1]["steps"].append({
            "command": result.name,
            "error": result.message if result.failed else "",
            "capacity": handler.capacity_ul,
            **handler.get_system_status(),
        })

    def end_test(self, data, result):
        self.runs[-1]["status"] = result.status


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    output = root / "reports" / "robot"
    recorder = ReplayRecorder()
    code = robot.run(str(root / "tests" / "robot"), outputdir=str(output), listener=[recorder])
    runs = [run for run in recorder.runs if run["steps"]]
    if not runs:
        raise SystemExit(code or "No simulator commands were recorded.")

    template = (root / "replay_template.html").read_text(encoding="utf-8")
    template = template.replace("<!--SCENE-->", (root / "scene.html").read_text(encoding="utf-8"))
    # Keep test names and errors inside the JSON block, even if they contain HTML.
    payload = json.dumps(runs).replace("<", "\\u003c")
    page = output / "replay.html"
    page.write_text(template.replace("<!--RUNS-->", payload), encoding="utf-8")
    print(f"Replay:  {page.as_uri()}")
    raise SystemExit(code)

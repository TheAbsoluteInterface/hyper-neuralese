"""Hidden objective verifier. Run from the benchmark root with the project path."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(f"VERIFIER FAIL: {message}")


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: verify.py PROJECT")
    project = Path(sys.argv[1]).resolve()
    if not (project / "taskplanner").is_dir():
        fail("project path missing taskplanner package")
    sys.path.insert(0, str(project))
    from taskplanner import Task, plan, total_duration

    mixed = [
        Task.from_mapping({"id": 30, "deps": [10], "priority": 7, "duration": 2}),
        Task.from_mapping({"id": "10", "priority": 1, "duration": 0}),
        Task.from_mapping({"id": "20", "priority": 7, "duration": 1}),
        Task.from_mapping({"id": 40, "deps": [30, "20"], "priority": 9, "duration": 4}),
        Task.from_mapping({"id": "05", "priority": 7, "duration": 1}),
    ]
    expected = ["05", "20", "10", "30", "40"]
    if plan(mixed) != expected:
        fail(f"mixed numeric/string priority order was {plan(mixed)!r}, expected {expected!r}")
    if total_duration(mixed) != 8:
        fail("total_duration omitted a zero-duration task or miscounted")

    try:
        plan([Task("root", ("absent",))])
    except ValueError as error:
        if "unknown dependency" not in str(error):
            fail(f"unknown dependency error was {error!r}")
    else:
        fail("unknown dependency was accepted")

    try:
        plan([Task("left", ("right",)), Task("right", ("left",))])
    except ValueError as error:
        if "dependency cycle" not in str(error):
            fail(f"cycle error was {error!r}")
    else:
        fail("cycle was accepted")

    with tempfile.TemporaryDirectory() as directory:
        task_file = Path(directory) / "tasks.json"
        task_file.write_text(json.dumps([
            {"id": 30, "deps": [10], "priority": 7, "duration": 2},
            {"id": 10, "priority": 1, "duration": 0},
            {"id": 20, "priority": 7, "duration": 1},
            {"id": 40, "deps": [30, 20], "priority": 9, "duration": 4},
            {"id": "05", "priority": 7, "duration": 1},
        ]), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "taskplanner.cli", str(task_file), "--json"],
            cwd=project, capture_output=True, text=True,
        )
        if result.returncode != 0:
            fail(f"JSON CLI exited {result.returncode}: {result.stderr.strip()}")
        try:
            output = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            fail(f"JSON CLI output was invalid: {error}")
        if output != {"order": expected, "total_duration": 8}:
            fail(f"JSON CLI output was {output!r}")

    print("VERIFIER PASS: ordering, ID normalization, errors, duration, and JSON CLI")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

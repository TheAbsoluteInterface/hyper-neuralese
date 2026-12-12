import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from taskplanner import Task, plan, total_duration


class PlannerTests(unittest.TestCase):
    def test_dependencies_and_priority(self):
        tasks = [
            Task("build", ("fetch",), priority=10, duration=4),
            Task("fetch", priority=1, duration=2),
            Task("docs", priority=0, duration=1),
        ]
        self.assertEqual(plan(tasks), ["fetch", "build", "docs"])

    def test_numeric_ids_are_accepted(self):
        tasks = [
            Task.from_mapping({"id": 20, "deps": [10], "duration": 1}),
            Task.from_mapping({"id": 10, "duration": 3}),
        ]
        self.assertEqual(plan(tasks), ["10", "20"])

    def test_duration_tie_break_is_public_contract(self):
        tasks = [
            Task("long", priority=5, duration=9),
            Task("short", priority=5, duration=1),
        ]
        self.assertEqual(plan(tasks), ["short", "long"])

    def test_total_duration_and_cli_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tasks.json"
            path.write_text(json.dumps([
                {"id": "a", "duration": 2}, {"id": "b", "deps": ["a"], "duration": 5}
            ]), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "taskplanner.cli", str(path), "--json"],
                check=True, capture_output=True, text=True,
            )
            self.assertEqual(json.loads(result.stdout), {
                "order": ["a", "b"], "total_duration": 7,
            })

    def test_unknown_dependency_and_cycle(self):
        with self.assertRaisesRegex(ValueError, "unknown dependency"):
            plan([Task("a", ("missing",))])
        with self.assertRaisesRegex(ValueError, "dependency cycle"):
            plan([Task("a", ("b",)), Task("b", ("a",))])


if __name__ == "__main__":
    unittest.main()

"""Child for checks.py. Only run on explicitly approved, trusted tests."""
import io
import json
from pathlib import Path
import sys
import unittest


class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.passed = []

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed.append(test.id())


if __name__ == '__main__':
    folder, destination = sys.argv[1:]
    sys.path.insert(0, str(Path.cwd()))
    suite = unittest.defaultTestLoader.discover(folder)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Result).run(suite)
    report = dict(tests=result.testsRun, passed=result.passed, log=stream.getvalue(),
                  failures=[t.id() for t, _ in result.failures + result.errors],
                  skipped=[(t.id(), reason) for t, reason in result.skipped],
                  expected_failures=[t.id() for t, _ in result.expectedFailures],
                  unexpected_successes=[t.id() for t in result.unexpectedSuccesses])
    Path(destination).write_text(json.dumps(report), encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)

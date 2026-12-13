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


class TracedResult(Result):
    """Keep file and first line only, and only for failed test cases."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.failed_calls = set()

    def trace(self, frame, event, arg):
        if event == 'call':
            code = frame.f_code
            name = paths.get(code.co_filename)
            if name:
                self.current.add((name, code.co_firstlineno))

    def startTest(self, test):
        super().startTest(test)
        self.before = len(self.failures) + len(self.errors)
        self.current = set()
        self.previous = sys.getprofile()
        sys.setprofile(self.trace)

    def stopTest(self, test):
        sys.setprofile(self.previous)
        if len(self.failures) + len(self.errors) > self.before:
            self.failed_calls.update(self.current)
        super().stopTest(test)


if __name__ == '__main__':
    folder, destination, *extra = sys.argv[1:]
    if extra:
        paths = {str(Path(p).absolute()): p for p in json.loads(Path(extra[0]).read_bytes())}
    sys.path.insert(0, str(Path.cwd()))
    suite = unittest.defaultTestLoader.discover(folder)
    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2,
                                     resultclass=TracedResult if extra else Result)
    result = runner.run(suite)
    report = dict(tests=result.testsRun, passed=result.passed, log=stream.getvalue(),
                  failures=[t.id() for t, _ in result.failures + result.errors],
                  skipped=[(t.id(), reason) for t, reason in result.skipped],
                  expected_failures=[t.id() for t, _ in result.expectedFailures],
                  unexpected_successes=[t.id() for t in result.unexpectedSuccesses])
    if extra:
        report.update(calls=sorted(result.failed_calls), problems=[
            [t.id(), detail] for t, detail in result.failures + result.errors])
    Path(destination).write_text(json.dumps(report), encoding='utf-8')
    sys.exit(0 if result.wasSuccessful() else 1)

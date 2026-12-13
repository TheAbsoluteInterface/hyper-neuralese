"""A single approved operation. Recipes are data, never shell commands."""
from importlib import metadata
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import json

from .workspace import archive, digest, encoded, fingerprint, load, local, scope

RUNNER = Path(__file__).with_name('_runner.py')


def binding():
    packages = sorted((p.name or '', p.version or '') for p in metadata.distributions())
    # Only the digest leaves this function. Do not store or emit the environment.
    return digest(encoded([scope(), sys.executable, sys.version, packages,
                           dict(os.environ), digest(RUNNER.read_bytes()),
                           getattr(os, 'getgroups', lambda: [])(), fingerprint(['.'])]))


def plan(folder, manifest=None):
    if not local(folder).is_dir():
        raise ValueError('missing test directory')
    expected = None
    if manifest is not None:
        expected = local(manifest).read_text(encoding='utf-8').splitlines()
        if not expected or not all(expected) or len(expected) != len(set(expected)):
            raise ValueError('expected one unique test ID per line')
    return dict(operation='unittest discover', folder=folder, manifest=manifest,
                expected=expected, version=binding())


def assess(spec, code, report, output, current):
    expected = spec['expected']
    if report is None:
        return dict(status='review', exit=code, output=output, reason='no structured result')
    actual = report['passed']
    clean = (code == 0 and not output and spec['version'] == current and
             not any(report[k] for k in ('skipped', 'failures', 'expected_failures', 'unexpected_successes'))
             and report['tests'] == len(actual) and len(actual) > 0 and len(set(actual)) == len(actual))
    summary = dict(operation=spec['operation'], folder=spec['folder'], exit=code,
                   tests=report['tests'], passed=len(actual), version=spec['version'])
    if clean and expected and sorted(actual) == sorted(expected):
        return dict(summary, status='verified', manifest=spec['manifest'])
    if clean and not expected:
        return dict(summary, status='observed', coverage='unknown')
    details = {k: report[k] for k in ('failures','skipped','expected_failures','unexpected_successes')}
    if expected:
        details.update(missing=sorted(set(expected) - set(actual)),
                       extra=sorted(set(actual) - set(expected)))
    return dict(summary, status='review', changed=current != spec['version'], output=output,
                log=report['log'], **details)


def execute(folder, trace=None):
    with tempfile.TemporaryDirectory() as tmp:
        destination = Path(tmp) / 'result.json'
        extra = []
        if trace is not None:
            config = Path(tmp) / 'trace.json'
            config.write_text(json.dumps(trace), encoding='utf-8')
            extra.append(str(config))
        proc = subprocess.run([sys.executable, '-I', '-B', '-W', 'default', str(RUNNER),
                               folder, str(destination), *extra], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=120, check=False)
        output = proc.stdout.decode(errors='backslashreplace')
        report = json.loads(destination.read_bytes()) if destination.is_file() else None
    return proc.returncode, report, output


def check(folder, manifest=None, *, run=False, save=False, recipe=None):
    if recipe:
        prior = load(recipe, 'check')['plan']
        spec = plan(prior['folder'], prior['manifest'])
        if spec != prior:
            raise ValueError('stale recipe; review and plan again')
    else:
        spec = plan(folder, manifest)
    if not run:
        return dict(spec, status='preview')
    code, report, output = execute(spec['folder'])
    result = assess(spec, code, report, output, binding())
    if save:
        result['handle'] = archive('check', dict(plan=spec, exit=code,
                                                report=report, output=output))
    return result

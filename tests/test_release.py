import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install
from bench import score
from bench.fixtures.investigation.verify import SOURCE_HASHES


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.dict(os.environ, FREEHAND_HOME=str(self.home / 'fh'),
                         CODEX_HOME=str(self.home / 'cx'))
        env.start()
        self.addCleanup(env.stop)

    def test_install_twice(self):
        for host in ('codex', 'freehand'):
            with contextlib.redirect_stdout(io.StringIO()):
                install.install(host)
                install.install(host)
        fh = self.home / 'fh/commands/hyper-neuralese.md'
        cx = self.home / 'cx/skills/hyper-neuralese'
        self.assertEqual(fh.read_bytes(), (cx / 'SKILL.md').read_bytes())
        self.assertFalse((self.home / 'fh/skills').exists())
        self.assertIn('allow_implicit_invocation: false', (cx / 'agents/openai.yaml').read_text())

    def test_conflict_aborts_before_writing(self):
        root = self.home / 'cx/skills/hyper-neuralese'
        path = root / 'agents/openai.yaml'
        path.parent.mkdir(parents=True)
        path.write_text('custom')
        with self.assertRaises(SystemExit):
            install.install('codex')
        self.assertFalse((root / 'SKILL.md').exists())
        self.assertEqual(path.read_text(), 'custom')

    def test_freehand_refuses_dangling_symlink(self):
        path = self.home / 'fh/commands/hyper-neuralese.md'
        path.parent.mkdir(parents=True)
        path.symlink_to(self.home / 'missing')
        with self.assertRaises(SystemExit):
            install.install('freehand')


class BenchmarkTests(unittest.TestCase):
    def test_accounting(self):
        row = dict(input_tokens=100, cached_tokens=70, output_tokens=5,
                   model_calls=2, tool_calls=1)
        pairs = [{'plain': row}] * 2
        self.assertEqual(score.totals(pairs, 'plain'), (210, 70, 10, 4, 2))
        row['cached_tokens'] = 101
        with self.assertRaises(ValueError):
            score.totals(pairs, 'plain')

    def test_source_data(self):
        case = score.HERE / 'fixtures/investigation/project'
        for name, digest in SOURCE_HASHES.items():
            self.assertEqual(hashlib.sha256((case / name).read_bytes()).hexdigest(), digest)

    def test_log_collection(self):
        usage = dict(model_calls=3, tool_calls=2, input_tokens=80,
                     cached_tokens=16, output_tokens=30, cost_usd=0)
        result = dict(type='result', summary='private', status='done',
                      model='gpt-6.3-astra', usage=usage)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for task in score.CASES:
                for arm in score.MODES:
                    for trial in (1, 2):
                        path = root / f'{task}-{arm}-{trial}.jsonl'
                        path.write_text(json.dumps(result) + '\n')
            snapshot = score.collect(root)
            self.assertNotIn('private', json.dumps(snapshot))
            self.assertNotIn('cost_usd', json.dumps(snapshot))
            result['status'] = 'failed'
            path.write_text(json.dumps(result) + '\n')
            with self.assertRaises(ValueError):
                score.collect(root)

    def test_anonymous_snapshot(self):
        data = json.loads((score.HERE / 'results.json').read_text())
        for case in score.CASES:
            for pair in data[case]:
                self.assertEqual(set(pair), set(score.MODES))
                for row in pair.values():
                    self.assertEqual(set(row), set(score.FIELDS))
        with contextlib.redirect_stdout(io.StringIO()):
            score.report(data)

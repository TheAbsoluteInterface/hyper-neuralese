import json
from pathlib import Path
from unittest import TestCase

from hn import checks
from hn.meter import FIELDS, compare, measure, route, stages
from test_operations import Project


class Checks(Project):
    def setUp(self):
        super().setUp()
        Path('tests').mkdir()
        Path('ids.txt').write_text('test_local.Case.test_one\n')
        self.body('pass')

    def body(self, code):
        Path('tests/test_local.py').write_text(
            'import unittest\nclass Case(unittest.TestCase):\n    def test_one(self):\n        ' + code + '\n')

    def test_preview_does_not_execute(self):
        self.body('open("unsafe", "w").close()')
        self.assertEqual(self.cli('check')['status'], 'preview')
        self.assertFalse(Path('unsafe').exists())

    def test_manifest_is_required_for_receipt(self):
        self.assertEqual(self.cli('check','--run')['status'], 'observed')
        self.assertEqual(self.cli('check','--run','--expect','ids.txt')['status'], 'verified')
        Path('ids.txt').write_text('test_local.Case.test_two\n')
        report = checks.check('tests','ids.txt',run=True)
        self.assertEqual(report['status'], 'review')
        self.assertEqual(report['missing'], ['test_local.Case.test_two'])
        self.assertEqual(report['extra'], ['test_local.Case.test_one'])

    def test_fresh_recipe_and_expiry(self):
        result = self.cli('check','--run','--expect','ids.txt','--save')
        key = result['handle']
        self.assertTrue(self.cli('expand','check',key)['historical'])
        self.assertEqual(self.cli('check','--recipe',key)['status'], 'preview')
        self.assertEqual(self.cli('check','--recipe',key,'--run')['status'], 'verified')
        Path('requirements.txt').write_text('pkg==1')
        with self.assertRaises(ValueError):
            checks.check(None, recipe=key, run=True)

    def test_never_claim_false_success(self):
        for body in ('self.skipTest("later")', 'self.fail("rare error")', 'print("OK")',
                     'import os; os._exit(0)', 'import warnings; warnings.warn("notice")',
                     'open("new-file","w").close()'):
            with self.subTest(body=body):
                self.body(body)
                result = checks.check('tests','ids.txt',run=True)
                self.assertEqual(result['status'], 'review')
                if 'rare error' in body:
                    self.assertIn('rare error', result['log'])
                if 'notice' in body:
                    self.assertIn('notice', result['output'])

    def test_zero_tests(self):
        Path('tests/test_local.py').unlink()
        self.assertEqual(checks.check('tests',run=True)['status'], 'review')


class Telemetry(TestCase):
    def test_meter(self):
        usage = dict(input_tokens=1500, cached_tokens=500, output_tokens=100, model_calls=2, tool_calls=1)
        records = [dict(type='retry', detail='hidden'), dict(type='tool_end', result='秘密'),
                   dict(type='result', status='done', summary='hidden', usage=usage)]
        fmt = '09:00:00 turn {} | context 1,000 / 272,000 tokens | total in {} (cached {}) out {} | 0.1 min elapsed'
        log = [fmt.format(1,1000,0,20), fmt.format(2,'1,500',500,100)]
        row = measure(map(json.dumps,records),log)
        self.assertEqual(stages([line.replace(' / 272,000', '') for line in log]), row['stages'])
        self.assertEqual(row['tool_bytes'], [6])
        self.assertEqual(row['retries'], 1)
        self.assertEqual(row['stages'][1]['output_tokens'], 80)
        self.assertNotIn('hidden', json.dumps(row))
        self.assertIsNone(compare([row])['per_success'])
        with self.assertRaises(ValueError):
            measure(map(json.dumps,records),log[:1])
        with self.assertRaises(ValueError):
            stages(log[1:])
        with self.assertRaises(ValueError):
            stages(log[:1]+[fmt.format(2,'1,500',501,100)])

    def test_router(self):
        a = dict(input_tokens=10, cached_tokens=0, output_tokens=2, retries=0, done=True, verified=True)
        b = dict(a, input_tokens=5)
        h = dict(v1=[a,a], helper=[b,b])
        self.assertEqual(route('simple'), 'direct')
        self.assertEqual(route('simple',remaining=50), 'pause')
        self.assertEqual(route('check','receipt'), 'v1')
        self.assertEqual(route('data', history=h, saved=10, overhead=2, cache_loss=8), 'v1')
        self.assertEqual(route('data', history=h, saved=10), 'helper')
        b['verified'] = False
        self.assertEqual(route('data', history=h, saved=10), 'v1')
        self.assertEqual(compare([a,b])['per_success'], 19)

    def test_public_replay(self):
        snap = json.loads((Path(__file__).resolve().parents[1]/'bench/v2/ledger.json').read_bytes())
        self.assertEqual(len(snap), 6)
        for rows in snap.values():
            self.assertEqual(len(rows), 2)
            for row in rows:
                self.assertEqual(row['model_calls'], len(row['stages']))
                self.assertEqual(row['tool_calls'], len(row['tool_bytes']))
                for k in FIELDS:
                    self.assertEqual(sum(stage[k] for stage in row['stages']), row[k])
            self.assertEqual(compare(rows)['successes'], 2)
        self.assertEqual(compare(snap['verified'])['tokens'], 5357)
        self.assertEqual(compare(snap['repeat'])['tokens'], 8161)

    def test_returns_replay(self):
        from bench.v2.score import summarize
        snap = json.loads((Path(__file__).resolve().parents[1]/'bench/v2/returns.json').read_bytes())
        for name, total in [('repeat', 8885), ('verified', 5446)]:
            summary = summarize(snap[name])
            self.assertEqual(summary['tokens'], total)
            self.assertEqual(summary['successes'], 2)

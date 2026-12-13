import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from bench.v2 import ledger
from hn import data, evidence, workspace as ws
from hn.__main__ import main


class Project(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        env = patch.dict(os.environ, HOME=str(root), USERPROFILE=str(root))
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(os.chdir, Path.cwd())
        project = root / 'project'
        project.mkdir()
        os.chdir(project)

    def cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(list(args))
        return json.loads(out.getvalue())


class Tables(Project):
    def test_complete_ledger(self):
        ledger.generate(Path.cwd())
        output = self.cli('group', 'sales.csv', 'store', 'totals.json', '--count', 'lines',
                          '--sum', 'revenue=qty*price', '--round', '2', 'half-up', '--verify')
        self.assertTrue(ledger.verify(Path.cwd()))
        self.assertEqual((output['rows'], output['input_rows']), (67, 1536))

    def test_round_once_and_keep_all_groups(self):
        Path('t.csv').write_text('k,x,n\n日本語,1.005,1\nÅ,-0.005,1\nz,0.004,2\nz,0.004,2\n')
        for mode, a, b in [('half-even', '1.00', '-0.00'), ('half-up', '1.01', '-0.01')]:
            for ext in ('csv', 'json'):
                output = mode + '.' + ext
                self.cli('group', 't.csv', 'k', output, '--sum', 'v=x*n', '--count', 'rows',
                         '--sum', 'raw=x', '--round', '2', mode, '--verify')
                results = data.read(output)
                self.assertEqual([r['v'] for r in results], ['0.02', b, a])
                self.assertEqual(results[0]['raw'], '0.01')
                self.assertEqual([r['k'] for r in results], ['z', 'Å', '日本語'])

    def test_readback_catches_drift(self):
        Path('t.csv').write_text('k,x\na,3.1000\n')
        opts = ('group', 't.csv', 'k', 'out.json', '--sum', 'v=x', '--verify')
        self.cli(*opts)
        original = hashlib.sha256(Path('t.csv').read_bytes()).digest()
        with self.assertRaises(FileExistsError):
            data.write([{'k': 'bad'}], 'out.json')
        Path('out.json').write_text('[{"k":"a","v":"3.1001"}]')
        with self.assertRaises(ValueError):
            data.verify_group('t.csv', original, 'out.json', 'k', {'v': ['x']},
                              places=None, rounding=None, count=None)

    def test_untrusted_text_is_only_data(self):
        Path('t.csv').write_text('k,x\na,touch SHOULD_NOT_EXIST\n')
        rows = data.read('t.csv')
        with self.assertRaises(ValueError):
            data.group(rows, 'k', {'v': ['x']})
        self.assertFalse(Path('SHOULD_NOT_EXIST').exists())

    def test_bad_tables(self):
        for filename, bad in [('t.csv', 'a,a\n1,2'), ('t.csv', 'a,b\n1'), ('t.json', '[]'),
                              ('t.json', '[{"k":1,"k":2}]'), ('t.json', '[{"x":NaN}]'),
                              ('t.json', '[{"x":1},{"y":2}]'), ('t.json', '[{"x":{}}]')]:
            Path(filename).write_text(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                data.read(filename)

    def test_exact_decimal_json(self):
        Path('t.json').write_text('[{"k":1,"v":9999999999999999.99},{"k":"1","v":0.01}]')
        rows = data.read('t.json')
        self.assertEqual(data.group(rows, 'k', {'sum': ['v']}), [{'k':'1','sum':'10000000000000000.00'}])

    def test_join_contracts(self):
        a, b = [{'id': 1, 'x': 0}], [{'id': '1', 'y': 2}, {'id': '1', 'y': None}]
        self.assertEqual(data.profile(b, 'id')['null_rows'], {'y': [2]})
        self.assertEqual(data.profile(b, 'id')['duplicates'], {'1': 2})
        self.assertEqual(len(data.join(a, b, 'id', '1:n')), 2)
        self.assertEqual(len(data.join(b, a, 'id', 'n:1')), 2)
        for x,y,rule in [(a,b,'1:1'),(a*2,b,'1:n'),(a,a,'1:1'),(a,[{'id':2}],'1:1'),
                         (a,b,'m:n'),(a,[{'id':None}],'1:1')]:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                data.join(x, y, 'id', rule)


class Workspace(Project):
    def setUp(self):
        super().setUp()
        Path('lib.py').write_text('def total():\n    return 1\n')
        Path('test_lib.py').write_text('def test_total():\n    assert total() == 1\n')
        Path('README.md').write_text('python -m unittest discover')

    def test_refs_and_edit(self):
        scan = self.cli('scan', '.', '--symbol', 'total', '--save')
        self.assertEqual(scan['files']['test_lib.py']['hits'][0]['call'], 2)
        self.assertIn('unittest', scan['files']['README.md']['runner_hints']['1'])
        old = scan['files']['lib.py']['sha256']
        self.cli('edit', 'lib.py', old, 'return 1', 'return 2')
        change = self.cli('delta', scan['base'])
        self.assertIn('+    return 2\n', change['changes']['lib.py'])
        self.assertIn('test_lib.py', change['possible_dependents'])
        with self.assertRaises(ValueError):
            ws.edit('lib.py', old, '2', '3')
        self.assertEqual(self.cli('clear'), {'removed':1})
        with self.assertRaises(ValueError):
            ws.delta(scan['base'])

    def test_renames_and_dependencies(self):
        Path('requirements.txt').write_text('x==1')
        key = ws.scan(['.'], save=True)['base']
        Path('requirements.txt').write_text('x==2')
        with self.assertRaises(ValueError):
            ws.delta(key)
        Path('lib.py').rename('new.py')
        with self.assertRaises(ValueError):
            ws.delta(key)

    def test_log_rare_failure_and_warnings(self):
        text = 'test_ok (test_work.Tests.test_ok) ... ok\n' * 5000
        text += 'warning: 東京\ntest_x (T.test_x) ... FAIL\nRan 5001 tests\nFAILED\n'
        Path('verbose.log').write_text(text)
        folded = self.cli('log', 'verbose.log', '--save')
        self.assertEqual(folded['omitted_ok_lines'], 5000)
        self.assertEqual(folded['other_lines'][0], [5001, 'warning: 東京'])
        self.assertIn('FAIL', folded['other_lines'][1][1])
        self.assertEqual(folded['status'], 'unverified')
        self.assertEqual(self.cli('expand', 'log', folded['handle'])['evidence']['raw'], text)
        Path('verbose.log').write_text('not a supported report')
        self.assertEqual(evidence.fold('verbose.log')['raw'], 'not a supported report')

    def test_scope_and_corruption(self):
        key = ws.scan(['lib.py'], save=True)['base']
        with patch.dict(os.environ, HN_SCOPE='other'):
            with self.assertRaises(ValueError):
                ws.delta(key)
        with patch('hn.workspace.time.time', return_value=10**11):
            with self.assertRaises(ValueError):
                ws.delta(key)
        (ws.store()/key).write_text('{}')
        with self.assertRaises(ValueError):
            ws.delta(key)

    def test_symlink_and_traversal(self):
        Path('link').symlink_to('lib.py')
        for name in ['../project/lib.py', 'link', '.']:
            with self.assertRaises(ValueError):
                ws.scan([name])


class SignedUnits(Project):
    def test_returns(self):
        from bench.v2 import returns
        returns.generate(Path.cwd())
        self.cli('group','returns.csv','zone','net.csv','--sum','units=units',
                 '--integer','units','--sum','net=units*rate','--round','2','half-even','--verify')
        self.assertTrue(returns.verify(Path.cwd()))

    def test_never_round_integer(self):
        from decimal import Inexact
        with self.assertRaises(Inexact):
            data.group([{'k': '1', 'v': '2.5'}], 'k', {'i': ['v']}, integers=['i'])

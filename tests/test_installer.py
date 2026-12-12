from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import install


class InstallerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        env = patch.dict(os.environ, {'HOME': tmp.name, 'USERPROFILE': tmp.name}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        output = redirect_stdout(StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    def test_presets(self):
        for host, folder, filename in [
            ('freehand', '.freehand', 'AGENTS.md'), ('codex', '.codex', 'AGENTS.md'),
            ('claude', '.claude', 'CLAUDE.md'), ('gemini', '.gemini', 'GEMINI.md'),
            ('opencode', '.config/opencode', 'AGENTS.md')
        ]:
            with self.subTest(host=host):
                root = self.base / folder
                path = root / filename
                skill = root / ('commands/hyper-neuralese.md' if host == 'freehand' else
                                'skills/hyper-neuralese/SKILL.md')
                self.assertFalse(install.install(host, status=True))
                install.install(host, dry_run=True)
                self.assertFalse(root.exists())
                root.mkdir(parents=True)
                original = 'Keep me!\r\nλ'.encode()
                path.write_bytes(original)
                install.install(host)
                install.install(host)
                self.assertTrue(install.install(host, status=True))
                self.assertEqual(path.read_text().count(install.PROMPT), 1)
                self.assertEqual(skill.read_bytes(), install.SKILL)
                install.install(host, default_only=True, remove=True)
                self.assertEqual(path.read_bytes(), original)
                self.assertTrue(skill.exists())
                install.install(host, remove=True)
                self.assertFalse(skill.exists())
                self.assertEqual(path.read_bytes(), original)

    def test_custom_paths(self):
        args = dict(host='custom', instructions=self.base / 'rules.md',
                    skills_dir=self.base / 'shared')
        install.install(**args, skill_only=True)
        self.assertFalse(args['instructions'].exists())
        self.assertTrue((self.base / 'shared/hyper-neuralese/SKILL.md').is_file())
        install.install(**args)
        with args['instructions'].open('ab') as out:
            out.write(b'New instruction\n')
        install.install(**args, remove=True)
        self.assertEqual(args['instructions'].read_bytes(), b'New instruction\n')

    def test_conflicting_and_invalid_paths(self):
        for options in [{}, {'instructions': 'rules.md', 'skill_only': True},
                        {'instructions': self.base / 'hyper-neuralese/SKILL.md',
                         'skills_dir': self.base}]:
            with self.assertRaises(SystemExit):
                install.install('custom', **options)

    def test_protect_user_edits(self):
        install.install('freehand')
        path = self.base / '.freehand/AGENTS.md'
        data = path.read_bytes().replace(b'Where safe', b'Edited')
        path.write_bytes(data)
        with self.assertRaises(SystemExit):
            install.install('freehand', remove=True)
        self.assertEqual(path.read_bytes(), data)
        self.assertTrue((self.base / '.freehand/commands/hyper-neuralese.md').is_file())

    def test_codex_override(self):
        override = self.base / '.codex/AGENTS.override.md'
        override.parent.mkdir()
        override.write_text('custom')
        install.install('codex', default_only=True)
        self.assertIn(install.PROMPT, override.read_text())
        self.assertFalse((override.parent / 'AGENTS.md').exists())
        self.assertFalse((override.parent / 'skills').exists())

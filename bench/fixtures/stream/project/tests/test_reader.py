from unittest import TestCase

from stream import lines


class Reader(TestCase):
    def test_empty(self):
        self.assertEqual(list(lines([b'', b''])), [])

    def test_boundaries(self):
        self.assertEqual(list(lines([b'a\r', b'\n\n'])), ['a', ''])

    def test_split_utf8(self):
        self.assertEqual(list(lines([b'\xc3', b'\xa9\n'])), ['é'])

    def test_cr(self):
        self.assertEqual(list(lines([b'\r\r\nlast\r'])), ['\r', 'last\r'])

    def test_truncated(self):
        with self.assertRaises(UnicodeDecodeError):
            list(lines([b'\xc3']))

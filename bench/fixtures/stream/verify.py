"""Independent whole-string oracle and consumption probes."""
from pathlib import Path
import random
import sys


def verify(lines):
    rng = random.Random(761)
    for _ in range(300):
        text = ''.join(rng.choices('a\r\n\n\r é🍃\u2028\t\x00', k=rng.randrange(100)))
        data = text.encode()
        cuts = [0, *sorted(rng.choices(range(len(data)+1), k=20)), len(data)]
        chunks = (data[i:j] for i, j in zip(cuts, cuts[1:]))
        parts = text.replace('\r\n', '\n').split('\n')
        if not parts[-1]:
            parts.pop()
        if list(lines(chunks)) != parts:
            raise ValueError('record mismatch')

    def source():
        yield b'ok\nnext\n'
        raise ValueError('read ahead')

    stream = lines(source())
    if next(stream) != 'ok' or next(stream) != 'next':
        raise ValueError('lazy delivery')
    for bad in (b'\xc3', b'\x80\n', b'\xed\xa0\x80'):
        stream = lines([b'ok\n' + bad])
        if next(stream) != 'ok':
            raise ValueError('lost valid prefix')
        try:
            next(stream)
        except UnicodeDecodeError:
            continue
        raise ValueError('missing strict decode error')
    print('VERIFIER PASS: 300 partitions, laziness, malformed records')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    from stream import lines
    verify(lines)

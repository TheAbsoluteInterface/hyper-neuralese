"""Shadow reduction for complete, UTF-8, verbose unittest logs, never a verdict."""
from pathlib import Path
import re

from .workspace import LIMIT, archive, digest, load, local

OK = re.compile(r'^test\w+ \([\w.]+\) \.\.\. ok$')


def fold(path, save=False):
    source = local(path)
    if not source.is_file() or source.stat().st_size > LIMIT:
        raise ValueError('expected a regular log up to 8 MiB')
    raw = source.read_bytes()
    text = raw.decode()
    keep = []
    omitted = 0
    for i, line in enumerate(text.splitlines(), 1):
        if OK.fullmatch(line):
            omitted += 1
        else:
            keep.append((i, line))
    result = dict(path=path, bytes=len(raw), sha256=digest(raw), omitted_ok_lines=omitted,
                  status='unverified', exit=None)
    if omitted:
        result['other_lines'] = keep
    else:
        result['raw'] = text
    if save:
        result['handle'] = archive('log', dict(path=path, raw=text))
    return result


def expand(key, kind):
    if kind not in ('check', 'log', 'base'):
        raise ValueError('unknown handle type')
    return dict(historical=True, evidence=load(key, kind))

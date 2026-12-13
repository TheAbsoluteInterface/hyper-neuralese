"""Explicit, bounded snapshots of trusted, local workspaces."""
import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import time

LIMIT = 8 * 1024 * 1024
TTL = 7 * 86400
HANDLE = re.compile('[0-9a-f]{64}')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def local(name):
    path = Path(name)
    if path.is_absolute() or '..' in path.parts or any(
            part.is_symlink() for part in (path, *path.parents)):
        raise ValueError(f'not a regular workspace path: {path}')
    return path


def files(roots):
    """Inventory explicit roots only. Reject symlinks rather than follow them."""
    paths = set()
    size = 0
    pending = list(map(local, roots))
    seen = set()
    while pending:
        p = pending.pop()
        if p in seen:
            continue
        seen.add(p)
        if len(seen) > 4096:
            raise ValueError('narrow scope: over 4096 entries')
        if p.is_symlink():
            raise ValueError(f'symlink in scope: {p}')
        if p.is_dir():
            for child in p.iterdir():
                if child.name not in ('.git', '__pycache__'):
                    pending.append(child)
        elif p.is_file():
            size += p.stat().st_size
            if size > LIMIT:
                raise ValueError('narrow scope: over 8 MiB')
            paths.add(p.as_posix())
        else:
            raise ValueError(f'missing or special path: {p}')
    return sorted(paths)


def fingerprint(roots):
    return digest(encoded({p: [digest(Path(p).read_bytes()), Path(p).stat().st_mode]
                           for p in files(roots)}))


def scope():
    cwd = Path.cwd()
    return digest(encoded([str(cwd), cwd.stat().st_dev, cwd.stat().st_ino,
                           getattr(os, 'getuid', lambda: None)(), os.getenv('HN_SCOPE', '')]))


def store():
    base = Path.home() / '.hn-evidence'
    for p in (base, base / scope()):
        p.mkdir(mode=0o700, exist_ok=True)
        if p.is_symlink() or not p.is_dir() or (os.name == 'posix' and (
                p.stat().st_mode & 0o077 or p.stat().st_uid != os.getuid())):
            raise ValueError('evidence directory must be private')
    return p


def archive(kind, payload):
    raw = encoded(dict(kind=kind, payload=payload, scope=scope()))
    if len(raw) > 2 * LIMIT:
        raise ValueError('evidence too large')
    key = digest(raw)
    folder = store()
    paths = [p for p in folder.iterdir() if HANDLE.fullmatch(p.name) and not p.is_symlink()]
    for p in paths:
        if time.time() - p.stat().st_mtime > TTL:
            p.unlink()
    target = folder / key
    if target.is_symlink():
        raise ValueError('unsafe evidence path')
    if not target.exists() and sum(p.exists() for p in paths) >= 16:
        raise ValueError('evidence store full; use hn clear')
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as f:
        f.write(raw)
    os.replace(f.name, target)
    return key


def load(key, kind):
    if not HANDLE.fullmatch(key):
        raise ValueError('invalid handle')
    path = store() / key
    if path.is_symlink() or not path.is_file() or time.time() - path.stat().st_mtime > TTL:
        raise ValueError('missing or expired handle')
    raw = path.read_bytes()
    if digest(raw) != key:
        raise ValueError('corrupt evidence')
    record = json.loads(raw)
    if record['scope'] != scope() or record['kind'] != kind:
        raise ValueError('wrong scope or handle type')
    return record['payload']


def clear():
    n = 0
    for path in store().iterdir():
        if HANDLE.fullmatch(path.name):
            path.unlink()
            n += 1
    return {'removed': n}


def snapshot(roots):
    return {f: Path(f).read_bytes().decode() for f in files(roots)}


def definitions(text, name, symbol=None):
    tree = ast.parse(text, filename=name)
    lines = text.splitlines()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if symbol is None or node.name == symbol:
                first = min([node.lineno] + [d.lineno for d in node.decorator_list])
                hit = dict(name=node.name, start=first, end=node.end_lineno)
                if symbol:
                    hit['source'] = '\n'.join(lines[first-1:node.end_lineno])
                yield hit
        elif symbol and isinstance(node, ast.Call):
            target = getattr(node.func, 'attr', getattr(node.func, 'id', None))
            if target == symbol:
                yield dict(call=node.lineno, source=lines[node.lineno - 1])


def scan(roots, symbol=None, save=False):
    texts = snapshot(roots)
    hits = {}
    for path, text in texts.items():
        info = dict(sha256=digest(text.encode()))
        if path.endswith('.py'):
            info['hits'] = list(definitions(text, path, symbol))
        elif Path(path).name.lower().startswith(('readme', 'contributing')):
            info['runner_hints'] = {i: s for i, s in enumerate(text.splitlines(), 1)
                                    if re.search(r'\b(unittest|pytest|make test|npm test)\b', s)}
        hits[path] = info
    result = {'files': hits}
    if save:
        result['base'] = archive('base', {'roots': roots, 'files': texts})
    return result


def delta(key):
    base = load(key, 'base')
    before = base['files']
    after = snapshot(base['roots'])
    if before.keys() != after.keys():
        raise ValueError('file set changed; rescan')
    changed = [k for k in after if after[k] != before[k]]
    if any(not k.endswith('.py') or Path(k).name in ('setup.py', 'conftest.py') for k in changed):
        raise ValueError('policy, data or configuration changed; rescan')
    diffs = {}
    symbols = set()
    for k in changed:
        old, new = before[k], after[k]
        diffs[k] = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), k, k))
        for text in (old, new):
            symbols.update(d['name'] for d in definitions(text, k))
    related = {k: sorted(s for s in symbols if s in text)
               for k, text in after.items() if k.endswith('.py') and k not in changed}
    return dict(base=key, changes=diffs, possible_dependents={k: v for k, v in related.items() if v},
                rerun_required=True)


def edit(name, expected, old, new):
    path = local(name)
    if not path.is_file() or path.stat().st_nlink != 1:
        raise ValueError('expected one regular file')
    raw = path.read_bytes()
    if digest(raw) != expected or not old or raw.count(old.encode()) != 1:
        raise ValueError('stale digest or non-unique target')
    updated = raw.replace(old.encode(), new.encode())
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(updated)
    temp = Path(f.name)
    try:
        temp.chmod(stat.S_IMODE(path.stat().st_mode) & 0o777)
        if local(path).read_bytes() != raw:
            raise ValueError('concurrent edit')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return {'changed': name, 'sha256': digest(updated)}

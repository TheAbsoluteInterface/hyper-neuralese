"""One small entry point. Only import the selected family."""
import argparse
import csv
import json
import subprocess
from decimal import DecimalException
from pathlib import Path


def tables(p):
    q = p.add_parser('inspect', help='table fields, blanks, duplicate keys')
    q.add_argument('file', nargs='+')
    q.add_argument('--key')
    for name in ('join', 'group'):
        q = p.add_parser(name, help='strict join' if name == 'join' else 'exact grouped sums')
        q.add_argument('input')
        if name == 'join':
            q.add_argument('right')
            q.add_argument('cardinality', choices=['1:1', '1:n', 'n:1'])
        q.add_argument('key')
        q.add_argument('output')
        if name == 'group':
            q.add_argument('--integer', action='append', default=[], metavar='NAME',
                           help='emit this sum as an exact integer; never round it')
            q.add_argument('--verify', action='store_true', help='independent rational readback check')
            q.add_argument('--count', metavar='NAME')
            q.add_argument('--sum', action='append', default=[], metavar='NAME=COL[*COL]')
            q.add_argument('--round', nargs=2, metavar=('PLACES', 'half-up|half-even'))


def table(a):
    from . import data
    if a.action == 'inspect':
        return {name: data.profile(data.read(name), a.key) for name in a.file}
    if a.action == 'group' and a.verify:
        from hashlib import sha256
        original = sha256(Path(a.input).read_bytes()).digest()
    rows = data.read(a.input)
    if a.action == 'join':
        result = data.join(rows, data.read(a.right), a.key, a.cardinality)
    else:
        sums = {}
        for expr in a.sum:
            name, cols = expr.split('=', 1)
            if not name or name in sums:
                raise ValueError('blank or duplicate sum name')
            sums[name] = cols.split('*')
        places, rounding = (int(a.round[0]), a.round[1]) if a.round else (None, None)
        result = data.group(rows, a.key, sums, places=places, rounding=rounding, count=a.count, integers=a.integer)
    output = data.write(result, a.output)
    if a.action == 'group' and a.verify:
        output.update(data.verify_group(a.input, original, a.output, a.key, sums,
                                        places=places, rounding=rounding, count=a.count, integers=a.integer))
    return output



def operations(p):
    q = p.add_parser('scan', help='Python declarations and runner hints')
    q.add_argument('paths', nargs='+')
    q.add_argument('--symbol')
    q.add_argument('--save', action='store_true')
    p.add_parser('delta', help='compare to a saved scan').add_argument('base')
    q = p.add_parser('edit', help='replace a unique literal in one file')
    for name in ('file', 'digest', 'old', 'new'):
        q.add_argument(name)
    q = p.add_parser('log', help='show non-success lines of verbose unittest logs')
    q.add_argument('file')
    q.add_argument('--save', action='store_true')
    q = p.add_parser('expand', help='read historical evidence')
    q.add_argument('kind', choices=['check', 'log', 'base'])
    q.add_argument('key')
    p.add_parser('clear', help='delete saved evidence for this workspace and scope')
    for name, help_text in [('debug', 'show functions reached by failing unittest cases'),
                            ('brief', 'append fresh failure evidence to a task on stdin')]:
        q = p.add_parser(name, help=help_text)
        q.add_argument('paths', nargs='+', help='source files or directories')
        q.add_argument('--tests', default='tests', metavar='DIR')
        q.add_argument('--limit', type=int, default=6000, help='source character limit')
        q.add_argument('--run', action='store_true', required=name == 'brief',
                       help='execute trusted project tests')
        if name == 'brief':
            q.add_argument('--full', action='store_true', help='use verbose JSON evidence')
            q.add_argument('--include', action='append', default=[], metavar='FILE')
    q = p.add_parser('check', help='preview or run trusted unittest discovery')
    q.add_argument('folder', nargs='?', default='tests')
    q.add_argument('--expect', metavar='TEST_IDS_FILE')
    q.add_argument('--recipe', metavar='HANDLE')
    q.add_argument('--run', action='store_true', help='execute trusted project code')
    q.add_argument('--save', action='store_true')


def operation(a):
    from . import workspace as ws
    if a.action == 'scan':
        return ws.scan(a.paths, a.symbol, a.save)
    if a.action == 'delta':
        return ws.delta(a.base)
    if a.action == 'edit':
        return ws.edit(a.file, a.digest, a.old, a.new)
    if a.action == 'clear':
        return ws.clear()
    if a.action == 'debug':
        from .debug import debug
        return debug(a.paths, a.tests, run=a.run, limit=a.limit)
    if a.action == 'check':
        from .checks import check
        if a.recipe and (a.folder != 'tests' or a.expect):
            raise ValueError('cannot override recipe arguments')
        return check(a.folder, a.expect, run=a.run, save=a.save, recipe=a.recipe)
    from . import evidence
    if a.action == 'log':
        return evidence.fold(a.file, a.save)
    return evidence.expand(a.key, a.kind)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='hn', description='Local, opt-in Hyper Neuralese operations')
    p = parser.add_subparsers(dest='action', required=True)
    tables(p)
    operations(p)
    q = p.add_parser('meter', help='extract anonymous Freehand counters')
    q.add_argument('events', type=Path)
    q.add_argument('--log', type=Path)
    a = parser.parse_args(argv)
    try:
        if a.action == 'brief':
            import sys
            from .debug import brief
            print(brief(sys.stdin.read(), a.include, a.paths, a.tests, limit=a.limit, full=a.full))
            return
        if a.action == 'meter':
            from .meter import measure
            with a.events.open(encoding='utf-8') as events:
                if a.log:
                    with a.log.open(encoding='utf-8') as log:
                        result = measure(events, log)
                else:
                    result = measure(events)
        elif a.action in ('inspect', 'group', 'join'):
            result = table(a)
        else:
            result = operation(a)
        print(json.dumps(result, ensure_ascii=False, separators=(',', ':')))
        if result.get('status') == 'review':
            raise SystemExit(1)
    except (SyntaxError, subprocess.TimeoutExpired, OSError, ValueError, KeyError, DecimalException, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()

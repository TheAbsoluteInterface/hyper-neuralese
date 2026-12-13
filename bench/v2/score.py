"""Offline replay. Run from repository root with python -m bench.v2.score."""
import argparse
import json
from math import isfinite
from pathlib import Path

from hn.meter import compare, FIELDS


def summarize(runs):
    for r in runs:
        if (len(r['stages']) != r['model_calls'] or len(r['tool_bytes']) != r['tool_calls']
                or any(sum(stage[k] for stage in r['stages']) != r[k] for k in FIELDS)):
            raise ValueError('inconsistent run')
    totals = compare(runs)
    for key in ('output_tokens', 'model_calls', 'tool_calls', 'seconds'):
        totals[key] = sum(r[key] for r in runs)
    return totals


def weighted(t, cached=1., output=1.):
    """Hypothetical input-equivalent units per success, not a quota prediction."""
    if not all(isfinite(x) and x >= 0 for x in (cached, output)):
        raise ValueError('weights must be finite and nonnegative')
    if not t['successes']:
        return None
    ordinary = t['tokens'] - t['cached'] - t['output_tokens']
    return (ordinary + cached*t['cached'] + output*t['output_tokens']) / t['successes']


def display(task, data, contender, cached, output):
    print(task, 'arm: passed  total  cached  output  calls  tools  seconds  weighted/verified')
    costs = {}
    for name, runs in data.items():
        t = summarize(runs)
        cost = weighted(t, cached, output)
        costs[name] = cost
        print(f"{name:>13}: {t['successes']}/{t['attempts']}  {t['tokens']:6}  "
              f"{t['cached']:6}  {t['output_tokens']:6}  {t['model_calls']:5}  "
              f"{t['tool_calls']:5}  {t['seconds']:7.2f}  " + ('n/a' if cost is None else f'{cost:.2f}'))
    a, b = costs['repeat'], costs[contender]
    if a and b is not None:
        print(f'  {contender} vs repeat: {b/a-1:+.1%} weighted units per success')


def report(cached=1., output=1.):
    folder = Path(__file__).resolve().parent
    for family, contender, tasks in [('tables', 'verified', ('ledger', 'returns')),
                                     ('repairs', 'compact', ('coding', 'billing', 'stream'))]:
        combined = {'repeat': [], contender: []}
        for task in tasks:
            data = json.loads((folder / (task + '.json')).read_bytes())
            if not data['repeat'] or len(data['repeat']) != len(data[contender]):
                raise ValueError('unmatched trials')
            display(task, data, contender, cached, output)
            for arm in combined:
                combined[arm].extend(data[arm])
        display(family, combined, contender, cached, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Relative weights, ordinary input = 1. Not plan usage.')
    parser.add_argument('--cached', type=float, default=1)
    parser.add_argument('--output', type=float, default=1)
    args = parser.parse_args()
    try:
        report(args.cached, args.output)
    except ValueError as exc:
        parser.error(str(exc))

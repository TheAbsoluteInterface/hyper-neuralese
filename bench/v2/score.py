"""Offline replay. Run from repository root with python -m bench.v2.score."""
import json
from pathlib import Path

from hn.meter import compare, FIELDS


def summarize(runs):
    for r in runs:
        if (len(r['stages']) != r['model_calls'] or len(r['tool_bytes']) != r['tool_calls']
                or any(sum(stage[k] for stage in r['stages']) != r[k] for k in FIELDS)):
            raise ValueError('inconsistent run')
    totals = compare(runs)
    for key in ('output_tokens', 'model_calls', 'seconds'):
        totals[key] = sum(r[key] for r in runs)
    return totals


def report():
    folder = Path(__file__).resolve().parent
    for task in ('ledger','returns'):
        data = json.loads((folder / (task + '.json')).read_bytes())
        print(task, 'arm: passed  total  cached  output  calls  seconds  total/verified')
        for name, runs in data.items():
            t = summarize(runs)
            print(f"{name:>13}: {t['successes']}/{t['attempts']}  {t['tokens']:6}  "
                  f"{t['cached']:6}  {t['output_tokens']:6}  {t['model_calls']:5}  "
                  f"{t['seconds']:7.2f}  {t['per_success']}")
        for key in ('per_success', 'uncached_per_success'):
            a, b = (summarize(data[k])[key] for k in ('repeat', 'verified'))
            if a and b:
                print(f'  verified vs repeat ({key}): {1-b/a:.1%} fewer')


if __name__ == '__main__':
    report()

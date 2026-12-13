"""Generate and score a fresh exact-decimal task, using an integer oracle."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

TASK = '''Summarize the sales.csv file in this directory. Write totals.json as a JSON array of objects with exactly store (string), lines (integer count) and revenue (string with two decimal places). Group by store, sort lexicographically by store, sum qty times price exactly, round once per group half up to cents. Leave the input unchanged. Verify the finished file and briefly report its path and group count.'''
HINT = '''Available local tool: hn group INPUT KEY OUTPUT --count NAME --sum 'NAME=COL*COL' --round 2 half-up (exact, sorted, decimal strings).'''


VERIFIED_HINT = "hn group INPUT KEY OUTPUT --count NAME --sum 'NAME=COL*COL' --round 2 half-up --verify writes sorted exact decimal strings, independently recomputes all groups with fractions, checks file and input digest."


def rows():
    for i in range(1536):
        yield f'S{(i * 23) % 67:03}', (i % 8) - 2, (i * 5011 + 5) % 100001


def generate(root):
    with (root / 'sales.csv').open('x', newline='') as f:
        w = csv.writer(f)
        w.writerow(['store', 'qty', 'price'])
        for k, n, p in rows():
            w.writerow([k, n, f'{p // 1000}.{p % 1000:03}'])


def verify(root):
    amounts = defaultdict(list)
    for k, n, p in rows():
        amounts[k].append(n * p)
    expected = []
    for k, items in sorted(amounts.items()):
        total = sum(items)
        cents = (abs(total) + 5) // 10
        value = ('-' if total < 0 else '') + f'{cents // 100}.{cents % 100:02}'
        expected.append(dict(store=k, lines=len(items), revenue=value))
    actual = json.loads((root / 'totals.json').read_bytes())
    return actual == expected and all(type(r['lines']) is int for r in actual)


if __name__ == '__main__':
    project = Path(sys.argv[2])
    if sys.argv[1] == 'generate':
        generate(project)
    elif sys.argv[1] == 'verify':
        sys.exit(0 if verify(project) else 1)
    else:
        sys.exit('use generate or verify')

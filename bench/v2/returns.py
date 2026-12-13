"""Separate signed-value fixture. Integer tenths of cents are the oracle."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

TASK = '''Create net.csv from returns.csv in this directory, with the header zone,units,net. For each zone sum units (write as a signed integer without decimals) and sum units times rate; round net only after summation to two decimals, half even, including negatives. Preserve text zone codes exactly. Sort ascending by Unicode code point, one row per zone. Do not change the source. Verify every result. Reply with the output path and zone count.'''
VERIFIED_HINT = "hn group INPUT KEY OUTPUT [--count NAME] --sum NAME=COL [--integer NAME] --sum 'NAME=COL*COL' --round 2 half-even --verify writes sorted exact decimal strings, independently recomputes all groups with fractions, checks file and input digest."


def rows():
    for i, zone in enumerate(('서울', 'Łódź', '01', '1', '南,北', 'Δ', 'å', 'Z', '🚚')):
        for n in range(50):
            yield zone, 1, 800 + 10 * n
            yield zone, -1, 800 + 10 * n
        yield zone, -1 if i % 2 else 1, 1005 + i * 10
        yield zone, 3, 40 * i


def generate(root):
    with (root/'returns.csv').open('x', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['zone','units','rate'])
        for z, u, v in rows():
            w.writerow([z, u, f'{v//1000}.{v%1000:03}'])


def verify(root):
    totals = defaultdict(int)
    counts = defaultdict(int)
    for z, u, v in rows():
        totals[z] += u * v
        counts[z] += u
    expected = [['zone','units','net']]
    for z, total in sorted(totals.items()):
        n, r = divmod(abs(total), 10)
        n += r > 5 or (r == 5 and n % 2 == 1)
        expected.append([z, str(counts[z]), ('-' if total < 0 else '') + f'{n//100}.{n%100:02}'])
    with (root/'net.csv').open(encoding='utf-8', newline='') as f:
        return list(csv.reader(f)) == expected


if __name__ == '__main__':
    root = Path(sys.argv[2])
    if sys.argv[1] == 'generate':
        generate(root)
    elif sys.argv[1] == 'verify':
        sys.exit(0 if verify(root) else 1)
    else:
        sys.exit('use generate or verify')

"""Independent day-by-day oracle using a common integer denominator."""
from datetime import date, timedelta
from math import lcm
from pathlib import Path
import random
import sys


SCALE = lcm(28, 29, 30, 31)
DAY = timedelta(days=1)


def oracle(start, stop):
    groups = []
    cursor = start
    while cursor < stop:
        if not groups or groups[-1][0].month != cursor.month:
            last = date(cursor.year, cursor.month, 28)
            while last != date.max and (last + DAY).month == cursor.month:
                last += DAY
            groups.append([cursor, 0, last.day])
        groups[-1][1] += 1
        cursor += DAY
    return list(map(tuple, groups)), sum(days * (SCALE // length) for _, days, length in groups)


def verify(package):
    rng = random.Random(3742)
    intervals = [(date(2000, 4, 1), date(2000, 4, 2)), (date.min, date.min),
                 (date(9999, 11, 30), date.max), (date(1899, 12, 31), date(1901, 3, 1)),
                 (date(1999, 12, 31), date(2001, 3, 1))]
    for _ in range(60):
        start = date.fromordinal(rng.randint(1, date.max.toordinal() - 800))
        intervals.append((start, start + DAY * rng.randrange(800)))
    rates = [0, 15, -15, 75, -1001, 10**60 + 1, -10**40 - 13]
    for start, stop in intervals:
        parts, units = oracle(start, stop)
        if list(package.periods(start, stop)) != parts:
            raise ValueError('wrong calendar segments')
        for rate in rates:
            expected = (abs(rate) * units + SCALE // 2) // SCALE
            actual = package.charge(rate, start, stop)
            if type(actual) is not int or actual != (-expected if rate < 0 else expected):
                raise ValueError('wrong invoice amount')
    for fn, args in [(package.charge, [1]), (package.periods, [])]:
        try:
            result = fn(*args, date.max, date.min)
            if fn is package.periods:
                list(result)
        except ValueError:
            continue
        raise ValueError('reversed dates accepted')
    print(f'VERIFIER PASS: {len(intervals)} intervals, {len(rates)*len(intervals)} amounts, reversed dates')


if __name__ == '__main__':
    sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
    import billing
    verify(billing)

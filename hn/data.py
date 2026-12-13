"""Strict local tables. No expression language, inferred join or float conversion."""
import csv
import json
import re
from collections import defaultdict
from decimal import Decimal, Inexact, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext
from pathlib import Path


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('duplicate JSON field')
    return result


def read(path):
    path = Path(path)
    with path.open(encoding='utf-8-sig', newline='') as f:
        if path.suffix.lower() == '.csv':
            reader = csv.reader(f, strict=True)
            names = next(reader, [])
            if not all(names) or len(names) != len(set(names)):
                raise ValueError('invalid CSV header')
            rows = [dict(zip(names, row, strict=True)) for row in reader]
        elif path.suffix.lower() == '.json':
            rows = json.load(f, object_pairs_hook=unique, parse_float=Decimal,
                             parse_constant=Decimal)
        else:
            raise ValueError('expected CSV or JSON array')
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict) or not rows[0]:
        raise ValueError('expected nonempty table')
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != rows[0].keys():
            raise ValueError(f'inconsistent fields at record {i}')
        for value in row.values():
            if isinstance(value, (list, dict)) or isinstance(value, Decimal) and not value.is_finite():
                raise ValueError(f'unsupported value at record {i}')
    return rows


def index(rows, key):
    groups = defaultdict(list)
    for i, row in enumerate(rows, 1):
        k = row[key]
        if type(k) not in (str, int) or not str(k).strip():
            raise ValueError(f'invalid {key} at record {i}')
        groups[str(k)].append(row)
    return dict(groups)


def profile(rows, key=None):
    nulls = {k: [i for i, r in enumerate(rows, 1) if r[k] in (None, '')] for k in rows[0]}
    info = dict(rows=len(rows), fields=list(rows[0]), null_rows={k: v for k, v in nulls.items() if v})
    if key:
        groups = index(rows, key)
        info.update(unique=len(groups), duplicates={k: len(v) for k, v in groups.items() if len(v) > 1})
    return info


def join(left, right, key, cardinality):
    if cardinality not in ('1:1', '1:n', 'n:1'):
        raise ValueError('specify 1:1, 1:n or n:1')
    a, b = index(left, key), index(right, key)
    if a.keys() != b.keys():
        raise ValueError(f'left only {sorted(a.keys()-b.keys())}; right only {sorted(b.keys()-a.keys())}')
    for rule, groups in zip(cardinality.split(':'), (a, b)):
        bad = [k for k, v in groups.items() if rule == '1' and len(v) > 1]
        if bad:
            raise ValueError(f'non-unique keys {bad}')
    if (left[0].keys() & right[0].keys()) - {key}:
        raise ValueError('overlapping fields')
    return [r | l for k in sorted(a) for l in a[k] for r in b[k]]


def number(value):
    text = str(value)
    if not re.fullmatch(r'[+-]?[0-9]+(?:\.[0-9]+)?', text) or len(text) > 60:
        raise ValueError(f'invalid fixed-point amount: {text!r}')
    return Decimal(text)


def group(rows, key, sums, *, places=None, rounding=None, count=None, integers=()):
    """Sum columns or products of columns; quantize once after summing."""
    if not set(integers).issubset(sums):
        raise ValueError('unknown integer output column')
    if (not sums and not count) or key in sums or count in sums or count == key:
        raise ValueError('missing or conflicting output names')
    if (places is None) != (rounding is None) or places is not None and not 0 <= places <= 60:
        raise ValueError('supply both places (0..60) and rounding or neither')
    result = []
    with localcontext() as ctx:
        ctx.prec = 256
        for k, records in sorted(index(rows, key).items()):
            out = {key: k}
            if count:
                out[count] = len(records)
            for name, fields in sums.items():
                if len(fields) not in (1, 2):
                    raise ValueError('expected column or column product')
                ctx.traps[Inexact] = True
                total = Decimal(0)
                for row in records:
                    n = number(row[fields[0]])
                    total += n if len(fields) == 1 else n * number(row[fields[1]])
                if name in integers:
                    out[name] = int(total.to_integral_exact())
                    continue
                if places is not None:
                    ctx.traps[Inexact] = False
                    mode = {'half-up': ROUND_HALF_UP, 'half-even': ROUND_HALF_EVEN}[rounding]
                    total = total.quantize(Decimal(1).scaleb(-places), rounding=mode)
                out[name] = format(total, 'f')
            result.append(out)
    return result


def write(rows, path):
    path = Path(path)
    if path.suffix not in ('.csv', '.json'):
        raise ValueError('expected .csv or .json output')
    with path.open('x', encoding='utf-8', newline='') as f:
        if path.suffix == '.csv':
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        else:
            json.dump(rows, f, ensure_ascii=False, default=str, allow_nan=False)
    return dict(rows=len(rows), path=str(path))


def verify_group(source, original, path, key, sums, *, places, rounding, count, integers=()):
    """Recompute via rational arithmetic and integer tie-breaking, not Decimal."""
    from fractions import Fraction
    from hashlib import sha256

    rows = read(source)
    expected = {}
    for row in rows:
        k = str(row[key])
        values = expected.setdefault(k, {key: k})
        if count:
            values[count] = values.get(count, 0) + 1
        for name, fields in sums.items():
            value = Fraction(1)
            for field in fields:
                value *= Fraction(str(row[field]))
            values[name] = values.get(name, 0) + value
    actual = read(path)
    if len(actual) != len(expected):
        raise ValueError('wrong group count')
    for item, k in zip(actual, sorted(expected)):
        values = expected[k]
        if count and Path(path).suffix == '.csv':
            values[count] = str(values[count])
        for name in sums:
            total = values[name]
            if name in integers:
                if total.denominator != 1:
                    raise ValueError('non-integer result')
                values[name] = str(total.numerator) if Path(path).suffix == '.csv' else total.numerator
                continue
            if places is None:
                if type(item[name]) is not str or Fraction(item[name]) != total:
                    raise ValueError(f'wrong sum for {k!r}')
                values[name] = item[name]
                continue
            scale = 10 ** places
            n, rem = divmod(abs(total.numerator) * scale, total.denominator)
            if 2 * rem > total.denominator or (2 * rem == total.denominator and (
                    rounding == 'half-up' or n % 2)):
                n += 1
            sign = '-' if total < 0 else ''
            suffix = f'.{n % scale:0{places}d}' if places else ''
            values[name] = f'{sign}{n // scale}{suffix}'
        if item != values or any(type(item[f]) is not type(v) for f, v in values.items()):
            raise ValueError(f'verification failed for {k!r}')
    if sha256(Path(source).read_bytes()).digest() != original:
        raise ValueError('source changed')
    return {'verified': 'rational recomputation + readback', 'input_rows': len(rows)}

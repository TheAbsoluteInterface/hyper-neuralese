"""Anonymous counter extraction. Never replay text, paths or tool arguments."""
import json
import re
from collections import Counter

TURN = re.compile(r'^\d\d:\d\d:\d\d turn (\d+) \| context [\d,]+(?: / [\d,]+)? tokens '
                  r'\| total in ([\d,]+) \(cached ([\d,]+)\) out ([\d,]+) '
                  r'\| ([\d.]+) min elapsed')
FIELDS = ('input_tokens', 'cached_tokens', 'output_tokens')


def valid(values):
    if (any(type(x) is not int or x < 0 for x in values)
            or values[1] > values[0]):
        raise ValueError('invalid token counters')


def stages(lines):
    prev = [0, 0, 0]
    rows = []
    for line in lines:
        match = TURN.match(line)
        if not match:
            continue
        turn, *current = [int(x.replace(',', '')) for x in match.groups()[:4]]
        if turn != len(rows) + 1:
            raise ValueError('missing or repeated turn')
        delta = [a - b for a, b in zip(current, prev)]
        valid(delta)
        rows.append(dict(zip(FIELDS, delta), elapsed_min=float(match[5])))
        prev = current
    if not rows:
        raise ValueError('no Freehand counters')
    return rows


def measure(events, log=None, verified=None):
    result = None
    sizes = []
    retries = 0
    for line in events:
        event = json.loads(line)
        if result is not None:
            raise ValueError('expected one complete Freehand run')
        kind = event['type']
        if kind == 'result':
            result = event
        elif kind == 'tool_end':
            sizes.append(len(event['result'].encode()))
        elif kind == 'retry':
            retries += 1
    if not result:
        raise ValueError('missing final usage')
    usage = result['usage']
    keys = (*FIELDS, 'model_calls', 'tool_calls')
    valid([usage[k] for k in keys])
    output = {k: usage[k] for k in keys}
    output.update(done=result['status'] == 'done', verified=verified,
                  retries=retries, tool_bytes=sizes)
    if log is not None:
        rows = stages(log)
        if len(rows) != usage['model_calls'] or any(
                sum(r[k] for r in rows) != usage[k] for k in FIELDS):
            raise ValueError('stage ledger disagrees with final counters')
        output['stages'] = rows
    return output


def compare(records):
    """Failed attempts still cost tokens. No successes => no unit cost."""
    total = Counter()
    for row in records:
        valid([row[k] for k in FIELDS])
        total.update(attempts=1, successes=int(row['done'] is True and row['verified'] is True),
                     tokens=row['input_tokens'] + row['output_tokens'],
                     cached=row['cached_tokens'], retries=row['retries'])
    n = total['successes']
    return dict(total, per_success=total['tokens'] / n if n else None,
                uncached_per_success=(total['tokens'] - total['cached']) / n if n else None)


def route(task, choice='auto', *, history=None, saved=0, overhead=0, cache_loss=0,
          receipt=False, remaining=None, reserve=50):
    """Host advisory only. Supply matched histories for one task family."""
    if remaining is not None and remaining <= reserve:
        return 'pause'
    if task == 'simple':
        return 'direct'
    if choice in ('direct', 'v1'):
        return choice
    if choice == 'receipt':
        return 'receipt' if receipt else 'v1'
    if choice == 'helper':
        return 'helper'
    if saved <= overhead + cache_loss or not history:
        return 'v1'
    a, b = (compare(history[k]) for k in ('v1', 'helper'))
    if not a.get('successes') or a['attempts'] != b.get('attempts') or a['attempts'] < 2:
        return 'v1'
    if (b['successes'] != b['attempts'] or b['retries'] > a['retries']
            or b['per_success'] >= a['per_success']
            or b['uncached_per_success'] >= a['uncached_per_success']):
        return 'v1'
    return 'helper'

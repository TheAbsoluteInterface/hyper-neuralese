"""Summarize paired Freehand runs. Extract only usage counters, never prompts or replies."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ('coding', 'investigation')
MODES = ('plain', 'hn')
FIELDS = ('model_calls', 'tool_calls', 'input_tokens', 'cached_tokens', 'output_tokens')


def collect(root):
    data = {}
    for case in CASES:
        data[case] = []
        for trial in (1, 2):
            pair = {}
            for mode in MODES:
                path = root / f'{case}-{mode}-{trial}.jsonl'
                with path.open(encoding='utf-8') as stream:
                    result, = [e for e in map(json.loads, stream) if e['type'] == 'result']
                if result['status'] != 'done' or result['model'] != 'gpt-6.3-astra':
                    raise ValueError(f'Incomplete run or unexpected model: {path}')
                pair[mode] = {k: result['usage'][k] for k in FIELDS}
            data[case].append(pair)
    return data


def totals(pairs, mode):
    rows = [pair[mode] for pair in pairs]
    for row in rows:
        if any(type(row[k]) is not int or row[k] < 0 for k in FIELDS):
            raise ValueError('Invalid usage counter')
        if row['cached_tokens'] > row['input_tokens'] or not row['model_calls']:
            raise ValueError('Invalid session')
    calls, tools, inputs, cached, outputs = (sum(r[k] for r in rows) for k in FIELDS)
    return (inputs + outputs, inputs - cached + outputs, outputs, calls, tools)


def report(data):
    if set(data) != set(CASES) or any(len(data[k]) != 2 for k in CASES):
        raise ValueError('Expected two pairs per task')
    print('                       total   excl.cache   output   calls   tools')
    for label, pairs in [*data.items(), ('combined', sum(data.values(), []))]:
        plain, hn = (totals(pairs, mode) for mode in MODES)
        for mode, counts in zip(MODES, (plain, hn)):
            print(f'{label:14} {mode:5} {counts[0]:7} {counts[1]:12} {counts[2]:8} '
                  f'{counts[3]:7} {counts[4]:7}')
        print(' ' * 14 + 'saved ' + ' '.join(
            f'{1-y/x:{w}.1%}' if x else 'n/a'.rjust(w)
            for x, y, w in zip(plain, hn, (7, 12, 8, 7, 7))))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--collect', type=Path, metavar='DIR',
                     help='print anonymized usage JSON from eight local CLI logs')
    args = cli.parse_args()
    if args.collect:
        print(json.dumps(collect(args.collect), indent=2))
    else:
        report(json.loads((HERE / 'results.json').read_text()))

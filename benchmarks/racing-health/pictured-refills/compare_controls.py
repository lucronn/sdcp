"""Identify the first difference in the live controls and their camera pictures."""
import argparse
import json
from pathlib import Path

from study import COURSES, HERE


def turns(path):
    rows = (json.loads(line) for line in (path / 'turns.jsonl').read_bytes().splitlines())
    return {row['frame']: row for row in rows}


def compare(root):
    results = {}
    for road in COURSES:
        pair = {role: turns(root / road / (road + '-' + role)) for role in ('release', 'trial')}
        ticks = sorted(set(pair['release']) | set(pair['trial']))
        for index, tick in enumerate(ticks):
            a, b = pair['release'].get(tick), pair['trial'].get(tick)
            if a and b and [a['tool'], a['params']] == [b['tool'], b['params']]:
                continue
            row = dict(frame=tick, seconds=tick/20, previous_commands_matched=index,
                       same_picture=bool(a and b and a['image_sha256'] == b['image_sha256']))
            for role in pair:
                turn = pair[role].get(tick)
                row[role] = (dict(image=turn['image_sha256'], tool=turn['tool'], params=turn['params'])
                             if turn else None)
            results[road] = row
            break
        else:
            results[road] = dict(previous_commands_matched=len(ticks), frame=None)
    return results


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    data = compare(args.root)
    dest = HERE / 'first-controls.json'
    if args.check:
        assert json.loads(dest.read_bytes()) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + '\n')

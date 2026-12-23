"""Compare the extra Mac F run to both archived baselines and the first Linux F clocks."""
import argparse
import json
from itertools import zip_longest
from pathlib import Path

from study import HERE, ROLES
from pair import read
from race_scorecards import cards


def result(root):
    outputs, used = {}, set()
    builds = read(HERE / 'builds.json')
    labels = read(HERE / 'mac-cards.json')
    for role in ROLES:
        receipts = {}
        paths = {'mac': root / 'mac-f', 'linux': root / 'f'}
        streams = {}
        for host, folder in paths.items():
            race = folder / ('f-' + role)
            row = read(folder / (role + '-audit.json'))
            assert row['book'] == builds[role]['notebook'] and row['seconds'] == 120
            assert row['turns'] == row['matched'] and row['turns'] + row['decision_grid']['unobserved_points'] == 599
            assert row['drawn'] == 2400 and row['raw'] is None and row['saved'] == 0
            receipts[host] = dict(layout=row['layout'], best=row['hud_best'], crashes=row['crashes'],
                                  controls=row['turns'], complete=row['complete'])
            if host == 'mac':
                points = []
                for (card, _), start, detected in zip(cards(race), row['crash_frames'], row['printed_scores'], strict=True):
                    key = card['score_crop']
                    value = labels[key]
                    assert 0 <= card['frame'] - start < 4 and type(value) is int and detected in (None, value)
                    used.add(key)
                    points.append(value)
                assert len(points) == row['crashes']
                receipts[host].update(cards=points, best=max([row['hud_best'], *points]))
            else:
                receipts[host]['best'] = read(HERE / 'results.json')['roads']['f'][role]['best']
            streams[host] = [json.loads(line) for line in (race / 'turns.jsonl').read_bytes().splitlines()]
        assert receipts['linux']['layout'] == receipts['mac']['layout']
        match = 0
        difference = None
        for a, b in zip_longest(streams['linux'], streams['mac']):
            if a and b and (a['frame'],a['tool'],a['params']) == (b['frame'],b['tool'],b['params']):
                match += 1
                continue
            difference = {host: (dict(frame=t['frame'], image=t['image_sha256'], tool=t['tool'], params=t['params'])
                                  if t else None) for host, t in (('linux', a), ('mac', b))}
            break
        outputs[role] = dict(**receipts, matching_prefix=match, first_difference=difference)
    assert used == set(labels)
    return outputs


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    observed = result(args.root)
    dest = HERE / 'mac-f.json'
    if args.check:
        assert read(dest) == observed
    else:
        dest.write_text(json.dumps(observed, indent=2) + '\n')

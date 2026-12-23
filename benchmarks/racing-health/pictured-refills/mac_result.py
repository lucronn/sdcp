"""Compare both complete or incomplete host clocks and transcribe the Mac score cards."""
import argparse
import json
from pathlib import Path
import sys

from study import HERE
from pair import read
from race_scorecards import cards
sys.path.insert(0, str(HERE.parent / 'pictured-car-center'))
from cross_hosts import compare


def result(linux, mac):
    builds = read(HERE / 'builds.json')
    hosts = compare(linux, mac, builds=builds)
    labels = read(HERE / 'mac-cards.json')
    used = set()
    score = {}
    for role in ('release', 'trial'):
        audit = read(mac / (role + '-audit.json'))
        assert audit['book'] == builds[role]['notebook']
        assert audit['turns'] == audit['matched'] == hosts[role]['turns_by_host']['mac']
        assert audit['turns'] + audit['decision_grid']['unobserved_points'] == 599
        marks = []
        for (card, _), start, detected in zip(cards(mac / ('f-' + role)), audit['crash_frames'],
                                               audit['printed_scores'], strict=True):
            assert 0 <= card['frame'] - start < 4
            key = card['score_crop']
            value = labels[key]
            assert type(value) is int and value >= 0 and detected in (None, value)
            marks.append(value)
            used.add(key)
        assert len(marks) == audit['crashes']
        score[role] = dict(best=max([audit['hud_best'], *marks]), printed=marks,
                           crashes=audit['crashes'], complete=audit['complete'], controls=audit['turns'])
    assert used == set(labels)
    return dict(mac_scores=score, compared_with_linux=hosts)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('linux', type=Path)
    cli.add_argument('mac', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    outcome = result(args.linux, args.mac)
    dest = HERE / 'mac-f.json'
    if args.check:
        assert read(dest) == outcome
    else:
        dest.write_text(json.dumps(outcome, indent=2) + '\n')

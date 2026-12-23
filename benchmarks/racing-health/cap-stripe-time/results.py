"""Rebuild the registered race and notebook checks from the native recordings."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
import sys

from steering import replay

HERE = Path(__file__).resolve().parent
EARLIER = HERE.parent / 'confirm-the-crash'
sys.path.insert(0, str(EARLIER))
from measure import PREVIOUS, earlier_layouts, measure_stock, read, road_groups, verifier


def reply_timing(root, rows):
    timings = {}
    for role in ('release','trial'):
        elapsed = []
        for name, row in rows.items():
            folder = root / ('repeat' if 'original_clock' in row else 'roads') / name / f'{name}-{role}'
            turns = [json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
            assert len(turns) == row[role]['turns'] == 599
            elapsed.extend(turn['relay_ms'] for turn in turns)
        assert all(isfinite(t) and t >= 0 for t in elapsed)
        elapsed.sort()
        timings[role] = dict(replies=len(elapsed), median_ms=elapsed[ceil(.5*len(elapsed))-1],
                             p95_ms=elapsed[ceil(.95*len(elapsed))-1], max_ms=elapsed[-1])
    return timings


def measure(root):
    prior = earlier_layouts()
    for study in (PREVIOUS, EARLIER):
        prior.update(p['release']['layout'] for p in read(study / 'results.json')['fresh']['roads'].values())
    results = road_groups(root, HERE, prior, 'steering', partial(replay, include_car=True))
    for name in ('controls','fresh'):
        group = results[name]
        old, new = (group['totals'][role] for role in ('release','trial'))
        rows, checks = group['roads'], group['checks']
        for row in rows.values():
            interventions = row['steering']['over_budget']
            first = interventions[0]['frame'] if interventions else None
            assert row['first_different_control'] == first
        if name == 'controls':
            recovery = rows['height1']['trial']
            checks.update(higher_total=new['best_life'] > old['best_life'],
                          recovered_231277=recovery['best_life'] >= 374 and recovery['crashes'] <= 1)
            for key in ('confirm11','open6'):
                a, b = (rows[key][role] for role in ('release','trial'))
                checks[f"retained_{rows[key]['seed']}"] = b['crashes'] <= a['crashes'] and b['best_life'] >= a['best_life']
        else:
            checks['preserved_total'] = new['best_life'] >= old['best_life']
        group['organizer_round_trip'] = reply_timing(root, rows)
        group['declined_eligible_turn'] = [n for n,row in rows.items() if row['steering']['over_budget']]
        group['passed'] = all(checks.values())
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='recordings directory, or a new path with --restore')
    parser.add_argument('candidate', type=Path, help='candidate source from the practice package')
    parser.add_argument('kit', type=Path, help='organizer directory containing gga')
    parser.add_argument('--restore', type=Path, help='downloaded study assets')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.restore:
        verifier.restore_archives(args.restore, args.root, read(HERE / 'archives.json'))
    sys.path[:0] = [str(args.candidate.resolve()), str(args.kit.resolve())]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(HERE / 'builds.json')['trial']['agent']
    roads = measure(args.root.resolve())
    stock = measure_stock(args.root.resolve(), HERE)
    decision = verifier.qualification(roads, stock, HERE, installed_tests=756)
    for name, result in [('results',roads), ('stock',stock), ('qualification',decision)]:
        target = HERE / f'{name}.json'
        if args.restore or args.check:
            assert read(target) == result, target
        else:
            target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(decision, indent=2))


if __name__ == '__main__':
    main()

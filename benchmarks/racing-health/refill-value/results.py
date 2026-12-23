"""Check every visible scorecard and apply the registered three-entrant comparison."""
import argparse
import json
from pathlib import Path

from study import COURSES, HERE, ORDER, ROLES
from pair import read
from race_scorecards import audited_roads


def result(root):
    roads = audited_roads(root, read(HERE / 'card-labels.json'), HERE, COURSES, roles=ROLES)
    for name in roads:
        assert read(root / name / 'host.json')['order'] == list(ORDER[name])
    known = {row['release']['layout'] for folder in ('pictured-car-center', 'pictured-refills')
             for row in read(HERE.parent / folder / 'results.json')['roads'].values()}
    layouts = {name: group['release']['layout'] for name, group in roads.items()}
    fresh = ('q','r','s')
    familiar = ('e','f','o','p','stock')
    assert len(set(layouts.values())) == len(roads) and all(layouts[n] not in known for n in fresh)
    totals = {}
    for category, names in (('familiar', familiar), ('fresh', fresh), ('all', COURSES)):
        totals[category] = {role: {k: sum(roads[n][role][k] for n in names)
                                   for k in ('best', 'crashes', 'controls', 'missing')} for role in ROLES}
    seen, unseen = totals['familiar'], totals['fresh']
    e = roads['e']
    checks = dict(
        all_clocks=all(row['complete'] for group in roads.values() for row in group.values()),
        recover_e=e['trial']['best'] >= max(e['reader']['best'] + 3, e['release']['best']),
        familiar_crash_free=seen['trial']['crashes'] == 0,
        familiar_points=seen['trial']['best'] >= max(seen[r]['best'] for r in ('reader','release')),
        fresh_crashes=unseen['trial']['crashes'] <= min(unseen[r]['crashes'] for r in ('reader','release')),
        fresh_points=unseen['trial']['best'] >= max(unseen[r]['best'] for r in ('reader','release')),
    )
    return dict(roads=roads, totals=totals, selection=checks, qualifies_for_stock=all(checks.values()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    outcome = result(args.root)
    path = HERE / 'results.json'
    if args.check:
        assert read(path) == outcome
    else:
        path.write_text(json.dumps(outcome, indent=2) + '\n')
    print(outcome['selection'])

"""Apply the registered selection rule to the first five Linux pairs."""
import argparse
import json
from pathlib import Path
from study import COURSES, HERE
from pair import read
from race_scorecards import audited_roads


def score(root):
    roads = audited_roads(root, read(HERE / 'card-labels.json'), HERE, COURSES)

    previous = read(HERE.parent / 'pictured-car-center' / 'results.json')['roads']
    known_layouts = {pair['release']['layout'] for pair in previous.values()}
    layouts = {name: pair['release']['layout'] for name, pair in roads.items()}
    assert len(set(layouts.values())) == len(roads)
    assert not ({layouts['o'], layouts['p']} & known_layouts)

    def change(road, field):
        return roads[road]['trial'][field] - roads[road]['release'][field]

    checks = dict(
        complete=all(row['complete'] for road in roads.values() for row in road.values()),
        familiar=all(change(road, 'crashes') <= 0 and change(road, 'best') >= 0
                     for road in ('f', 'e', 'stock')),
        fresh_crashes=all(change(road, 'crashes') <= 0 for road in ('o', 'p')),
        fresh_points=sum(change(road, 'best') for road in ('o', 'p')) >= 0,
        improved=any(change(road, 'best') > 0 or change(road, 'crashes') < 0 for road in roads),
    )
    totals = {role: dict(controls=sum(pair[role]['controls'] for pair in roads.values()),
                         missing=sum(pair[role]['missing'] for pair in roads.values()),
                         crashes=sum(pair[role]['crashes'] for pair in roads.values()),
                         best_sum=sum(pair[role]['best'] for pair in roads.values()))
              for role in ('release', 'trial')}
    return dict(roads=roads, totals=totals, selection_checks=checks, qualifies_for_further_checks=all(checks.values()))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result = score(args.root)
    path = HERE / 'results.json'
    if args.check:
        assert read(path) == result
    else:
        path.write_text(json.dumps(result, indent=2) + '\n')
    print(result['selection_checks'])

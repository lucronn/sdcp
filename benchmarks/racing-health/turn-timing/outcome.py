"""Compare the predeclared road groups and record which notebook qualified."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import read, save


def outcome():
    package, builds = read(HERE / 'package.json'), read(HERE / 'builds.json')
    assert package['notebook'] == builds['trial']['notebook'] and package['agent'] == builds['trial']['agent']
    assert package['installed_tests'] == 743 and len(package['native_helpers']) == 6
    courses = read(HERE / 'courses.json')
    groups = {group: read(HERE / (group + '.json')) for group in courses}
    assert {g: len(v['roads']) for g, v in groups.items()} == {'primary': 12, 'unseen': 8}
    assert all(set(groups[g]['roads']) == set(courses[g]) for g in groups)
    assert all(row['passed'] == all(row['checks'].values()) for row in groups.values())
    previous = HERE.parent / 'later-side-contact'
    earlier = {n: p for g in ('primary','unseen') for n,p in read(previous / (g+'.json'))['roads'].items()}
    familiar = groups['primary']['roads']
    rescued = [n for n, p in earlier.items() if p['release']['crashes'] and not p['trial']['crashes']]
    assert len(rescued) == 3 and set(familiar) == set(earlier)
    clean = [n for n, p in read(previous / 'unseen.json')['roads'].items() if not p['release']['crashes']]
    assert len(clean) == 7
    points = {role:sum(familiar[n][role]['best'] for n in clean) for role in ('release','trial')}
    compatibility = read(HERE / 'other-games.json')
    assert compatibility['notebook'] == builds['trial']['notebook']
    assert all(r['matching'] == r['controls'] == 149 for r in compatibility['games'].values())
    return dict(familiar=groups['primary']['passed'], unseen=groups['unseen']['passed'],
                saved_road_crashes={n:familiar[n]['trial']['crashes'] for n in rescued},
                original_clean_points=points, historical_clean_points=sum(earlier[n]['trial']['best'] for n in clean),
                other_recorded_replies=sum(r['matching'] for r in compatibility['games'].values()),
                unqualified=['remaining historical roads', 'native stock games', 'both save layouts'],
                selected=builds['release']['notebook'], tested=builds['trial']['notebook'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = outcome()
    if args.check:
        assert result == read(HERE / 'outcome.json')
    else:
        save(HERE / 'outcome.json', result)
    print(result)

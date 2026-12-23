"""Apply the registered clock-only repeat, retaining the original eleven pairs."""
import argparse
from pathlib import Path

from scores import COURSES, FRESH, HERE, OLDER, audited_roads, evaluate_scores, read, save


def evaluate_repeat(root):
    original = read(HERE / 'regression.json')
    assert set(original['roads']) == set(OLDER + FRESH)
    failed_checks = [name for name, passed in original['checks'].items() if not passed]
    assert failed_checks == ['clocks']
    incomplete = [(road, role) for road, pair in original['roads'].items()
                  for role, race in pair.items() if not race['complete']]
    assert incomplete == [('u', 'release')]
    repeated = audited_roads(root, read(HERE / 'repeat-labels.json'), HERE, {'u': COURSES['u']})
    assert repeated['u']['release']['layout'] == original['roads']['u']['release']['layout']
    roads = {**original['roads'], **repeated}
    return evaluate_scores(roads, 'regression')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = evaluate_repeat(args.root.resolve())
    target = HERE / 'qualified-regression.json'
    if args.check:
        assert result == read(target)
    else:
        save(target, result)
    print(result['checks'])

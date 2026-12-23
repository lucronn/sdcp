"""Recalculate the two-life racing trial from the organizer captures and frozen participant."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

from confirmations import trace

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / 'after-result-card/fresh-roads'
sys.path.insert(0, str(PREVIOUS))
from report import earlier_layouts, measured_pair, read
from stock import measure as measure_stock

# The archived race readers also ship a different module called verify.
spec = spec_from_file_location('fresh_road_verifier', PREVIOUS / 'verify.py')
verifier = module_from_spec(spec)
spec.loader.exec_module(verifier)


def road_groups(root, study, historical, trace_field, trace_driver):
    builds = read(study / 'builds.json')
    labels = read(study / 'score-labels.json')
    courses = read(study / 'courses.json')
    seen = set()
    results = {'earlier_distinct_layouts': len(historical)}
    for group, schedule in courses.items():
        roads = {}
        for name, seed in schedule.items():
            first = 'trial' if len(seen) % 2 == 0 else 'release'
            pair = measured_pair(root / 'roads', root / 'repeat', study, name, (seed,120,first), builds, labels)
            layout = pair['release']['layout']
            assert layout not in seen and (group != 'unseen' or layout not in historical)
            seen.add(layout)
            directory = root / ('repeat' if 'original_clock' in pair else 'roads') / name
            pair[trace_field] = trace_driver(directory / f'{name}-trial')
            roads[name] = pair
        totals = {role: {k: sum(pair[role][k] for pair in roads.values())
                         for k in ('best_life','crashes','turns','camera_frames')}
                  for role in ('release','trial')}
        old, new = totals['release'], totals['trial']
        clean = [name for name, pair in roads.items() if pair['release']['crashes'] == 0]
        checks = {
            'clean_courses_exact': all(roads[n]['trial']['crashes'] == 0 and
                                       roads[n]['first_different_control'] is None and
                                       roads[n]['first_different_image'] is None for n in clean),
            'no_additional_crashes': new['crashes'] <= old['crashes'],
        }
        results['controls' if group == 'primary' else 'fresh'] = dict(
            roads=roads, totals=totals, clean_release_roads=clean,
            changed_steering=[n for n,p in roads.items() if p['first_different_control'] is not None],
            checks=checks)
    return results


def measure(root):
    historical = earlier_layouts() | {
        pair['release']['layout'] for pair in read(PREVIOUS / 'results.json')['fresh']['roads'].values()}
    results = road_groups(root, HERE, historical, 'confirmation', trace)
    for name in ('controls','fresh'):
        group = results[name]
        roads, checks = group['roads'], group['checks']
        old, new = (group['totals'][r] for r in ('release','trial'))
        if name == 'controls':
            recovery = roads['height1']['trial']
            repeated = roads['open6']
            checks.update(higher_total=new['best_life'] > old['best_life'],
                          recovered_231277=recovery['best_life'] >= 374 and recovery['crashes'] <= 1,
                          retained_669952=repeated['trial']['crashes'] <= 2 and
                          10 * repeated['trial']['best_life'] >= 9 * repeated['release']['best_life'])
        else:
            checks['preserved_total'] = new['best_life'] >= old['best_life']
        group['enabled_wider_steering'] = [n for n,p in roads.items() if p['confirmation']['enabled_at'] is not None]
        group['passed'] = all(checks.values())
    return results


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path, help='capture directory, or a new directory when restoring')
    parser.add_argument('candidate', type=Path, help='installed candidate practice source')
    parser.add_argument('kit', type=Path, help='organizer Python package directory')
    parser.add_argument('--restore', type=Path, help='directory containing downloaded release assets')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if args.restore:
        verifier.restore_archives(args.restore, root, read(HERE / 'archives.json'))
    sys.path[:0] = [str(args.candidate.resolve()), str(args.kit.resolve())]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(HERE / 'builds.json')['trial']['agent']
    roads = measure(root)
    stock = measure_stock(root, HERE)
    decision = verifier.qualification(roads, stock, HERE, installed_tests=755)
    for name, result in [('results',roads), ('stock',stock), ('qualification',decision)]:
        target = HERE / f'{name}.json'
        if args.check or args.restore:
            assert read(target) == result, target
        else:
            target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(decision, indent=2))


if __name__ == '__main__':
    main()

"""Record what the first-contact driver has actually qualified for."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_bytes())


def selection():
    package, builds = read('package.json'), read('builds.json')
    assert package['installed_tests'] == 744 and len(package['native_helpers']) == 6
    assert package['notebook'] == builds['trial']['notebook'] and package['agent'] == builds['trial']['agent']
    road_sets = read('roads.json')
    completed = {}
    counts = {}
    for name in ('primary', 'unseen', 'remaining'):
        if not (HERE/(name+'.json')).exists():
            continue
        report = read(name+'.json')
        if name in road_sets:
            assert set(report['roads']) == set(road_sets[name])
        assert report['passed'] == all(report['checks'].values())
        completed[name] = report['passed']
        counts[name] = len(report['roads'])
    assert counts['primary'] == 4 and counts['unseen'] == 8
    if 'remaining' in counts:
        assert counts['remaining'] == 42
    if (HERE/'stock-results.json').exists():
        data = read('stock-results.json')
        assert data['package'] == package and set(data['games']) == {'blarglike', 'cavebots', 'asteroid_capitalist'}
        assert set(data['saves']) == {'flat', 'nested'}
        completed.update(stock=data['stock_passes'], saves=all(v['cells'] == 24 for v in data['saves'].values()))
    required = {'primary', 'unseen', 'remaining', 'stock', 'saves'}
    passed = completed.keys() == required and all(completed.values())
    return dict(passed=passed, gates=completed, unrun=sorted(required-completed.keys()), roads=counts,
                candidate=builds['trial']['notebook'], selected=builds['trial' if passed else 'release']['notebook'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = selection()
    if args.check:
        assert data == read('selection.json')
    else:
        (HERE/'selection.json').write_text(json.dumps(data, indent=2)+'\n')
    print(data)

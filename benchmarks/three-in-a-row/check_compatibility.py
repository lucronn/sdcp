"""Evaluate the two saves, source-test logs and four matched stock games from hosted evidence."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'crate-pushing/goal-check'))
from roster import compare_circuits, read_circuit


def check(root):
    builds = json.loads((HERE/'builds.json').read_bytes())
    counts = {}
    circuits = {}
    for role, count in (('release', 579), ('trial', 583)):
        log = (root/'pair'/(role+'-tests.log')).read_text()
        assert re.search(rf'^Ran {count} tests in ', log, re.MULTILINE)
        assert 'skipped' not in log and log.rstrip().endswith('OK')
        counts[role] = count
        circuits[role] = read_circuit(root/'stock'/role, builds[role]['notebook'], raw=True)
    stock = compare_circuits(circuits['release'], circuits['trial'])
    saves = json.loads((root/'saves/saves.json').read_bytes())
    assert set(saves) == {'flat', 'nested'}
    for details in saves.values():
        assert details['notebook'] == builds['trial']['notebook'] and details['cells'] == 22
        assert details['rows'] == [{'game_id': 'placeholder', 'score': 0.0}]
    return dict(source_tests=counts, save_layouts=saves, stock=stock,
                passed=all(game['qualifies'] for game in stock.values()))


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    args=cli.parse_args()
    print(json.dumps(check(args.originals), indent=2))

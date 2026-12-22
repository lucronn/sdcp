"""Evaluate the two saves, source-test logs and four matched stock games from hosted evidence."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'crate-pushing/goal-check'))
from roster import compare_circuits, read_circuit


def check(root, study=HERE, expected_counts=(579,583)):
    builds = json.loads((study/'builds.json').read_bytes())
    counts = {}
    circuits = {}
    for role, count in zip(('release','trial'), expected_counts, strict=True):
        log = (root/'pair'/(role+'-tests.log')).read_text()
        assert re.search(rf'^Ran {count} tests in ', log, re.MULTILINE)
        assert 'skipped' not in log and log.rstrip().endswith('OK')
        counts[role] = count
        circuits[role] = read_circuit(root/'stock'/role, builds[role]['notebook'], raw=True)
    stock = compare_circuits(circuits['release'], circuits['trial'])
    saves = json.loads((root/'saves/saves.json').read_bytes())
    assert set(saves) == {'flat', 'nested'}
    for details in saves.values():
        assert details['notebook'] == builds['trial']['notebook']
        assert details['cells'] == builds['trial'].get('cells', 22)
        assert details['rows'] == [{'game_id': 'placeholder', 'score': 0.0}]
    return dict(source_tests=counts, save_layouts=saves, stock=stock,
                passed=all(game['qualifies'] for game in stock.values()))


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals', type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    cli.add_argument('--source-tests',type=int,nargs=2,default=(579,583))
    args=cli.parse_args()
    print(json.dumps(check(args.originals,args.study,args.source_tests), indent=2))

"""Replay either pinned participant on the same archived public practice packets."""
import argparse
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'rotating-hexagon/thumbnail'))
from replay_public import compare


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=('trial', 'release'))
    for name in ('openings', 'source', 'kit', 'racing', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--window', action='store_true', help='Check the toolbar revision')
    parser.add_argument('--study', choices=('visible-brackets',))
    args = parser.parse_args()
    study = HERE / (args.study or ('window' if args.window else ''))
    pins = json.loads((study / 'builds.json').read_bytes())
    rows = compare(args.openings.resolve(), args.source.resolve(), args.kit.resolve(),
                   args.racing.resolve(), agent_sha256=pins[args.role]['agent'])
    args.output.write_text(json.dumps(rows, indent=2)+'\n')
    print(sum(g['matching_decisions'] for g in rows.values()), 'matching public decisions')

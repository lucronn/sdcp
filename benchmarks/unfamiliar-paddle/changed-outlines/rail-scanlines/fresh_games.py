"""Play the registered fresh pair and retain independently reconstructed live outcomes."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from games import audit, play, read
from verify import live_timing


def pins():
    original = read(HERE / 'builds.json')
    return dict(parent=original['selected'], trial=original['trial'])


def receipts(root):
    return dict(games=audit(root, pins=pins()), times=live_timing(root))


def run(root, kit, source, parent, trial, output):
    play(root, kit, source, parent, trial, pins=pins(), day='2029-01-19', seed_salt='five-rail-rows')
    output.write_text(json.dumps(receipts(root), indent=2) + '\n')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('root', 'kit', 'source', 'parent', 'trial', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(*(getattr(args, name).resolve() for name in ('root', 'kit', 'source', 'parent', 'trial', 'output')))

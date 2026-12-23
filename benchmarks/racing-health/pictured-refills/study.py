"""Play and audit the first frozen refill-reader pair on each registered road."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import capture, game, role_report

COURSES = {
    'f': (223607, 120, 'trial'), 'e': (173205, 120, 'release'),
    'stock': (None, 30, 'trial'), 'o': (467903, 120, 'release'),
    'p': (479583, 120, 'trial'),
}

if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('road', choices=COURSES)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument('--play', choices=('release', 'trial'))
    mode.add_argument('--audit', choices=('release', 'trial'))
    args = cli.parse_args()
    root = args.root.resolve()
    if args.play:
        seed, seconds, _ = COURSES[args.road]
        game(root, args.road, args.play, minutes=seconds/60, seed=seed)
    elif args.audit:
        role_report(root, args.road, args.audit, audit=True, study=HERE, courses=COURSES)
    else:
        capture(root, args.road, study=HERE, courses=COURSES, runner=__file__, audit=True)

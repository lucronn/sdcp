"""Rebuild the three frozen entrants and play each course in its registered order."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'pictured-refills'
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import build as build_pair, capture, check_player, game, read, role_report

ROLES = ('release', 'reader', 'trial')
ORDER = {
    'e': ('release', 'reader', 'trial'), 'f': ('reader', 'trial', 'release'),
    'o': ('trial', 'release', 'reader'), 'p': ('release', 'trial', 'reader'),
    'stock': ('reader', 'release', 'trial'), 'q': ('trial', 'reader', 'release'),
    'r': ('release', 'reader', 'trial'), 's': ('reader', 'trial', 'release'),
}
SEEDS = dict(e=173205, f=223607, o=467903, p=479583, stock=None, q=517157, r=263350, s=410563)
COURSES = {road: (seed, 30 if road == 'stock' else 120, ORDER[road][0]) for road, seed in SEEDS.items()}


def build(root, study=HERE):
    build_pair(root, PARENT)
    previous = read(PARENT / 'builds.json')
    identities = read(study / 'builds.json')
    assert previous['release'] == identities['release'] and previous['trial'] == identities['reader']
    (root / 'trial').rename(root / 'reader')
    (root / 'trial.ipynb').rename(root / 'reader.ipynb')
    source = root / 'trial'
    shutil.copytree(root / 'reader', source)
    subprocess.run(['patch', '-p1', '-i', study / 'planner.patch'], cwd=source, check=True)
    subprocess.run([sys.executable, 'build_submission.py', root / 'trial.ipynb'], cwd=source, check=True)
    check_player(root, 'trial', identities['trial'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('road', choices=COURSES)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--play', choices=ROLES)
    action.add_argument('--audit', choices=ROLES)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.play:
        seed, seconds, _ = COURSES[args.road]
        game(root, args.road, args.play, minutes=seconds/60, seed=seed)
    elif args.audit:
        role_report(root, args.road, args.audit, audit=True, study=HERE, courses=COURSES)
    else:
        capture(root, args.road, study=HERE, courses=COURSES, runner=__file__, audit=True,
                builder=build, order=ORDER[args.road])

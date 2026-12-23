"""Qualify the frozen racing notebook on the three other stock games and both save layouts."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from study import HERE, build
from pair import read, save
from wider import stock
from stock_outcome import compare

GAMES = ('blarglike', 'cavebots', 'asteroid_capitalist')
BENCH = HERE.parents[1]


def qualify(root, case):
    players = root / 'players'
    build(players)
    if case == 'saves':
        subprocess.run(['sudo', 'mkdir', '-p', '/kaggle'], check=True)
        subprocess.run(['sudo', 'chown', str(os.getuid()), '/kaggle'], check=True)
        subprocess.run(['sudo', 'install', '-m', '0444', players/'trial.ipynb', '/entry.ipynb'], check=True)
        subprocess.run([sys.executable, BENCH/'four-color-memory/sequences/save_layouts.py',
                        players, root/'saves', '--notebook-sha256', read(HERE/'builds.json')['trial']['notebook']], check=True)
        return
    order = ('trial', 'release') if case == 'cavebots' else ('release', 'trial')
    for role in order:
        subprocess.run([sys.executable, __file__, players, case, '--play', role], check=True)
    comparison = compare(players, players, case, builds=read(HERE/'builds.json'))
    save(root/'comparison.json', comparison)
    if not comparison['passed']:
        raise ValueError(f'Original stock cameras, controls, scores or decision clocks differ in {case}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('case', choices=(*GAMES, 'saves'))
    cli.add_argument('--play', choices=('release','trial'))
    args = cli.parse_args()
    if args.play:
        stock(args.root.resolve(), args.case, args.play)
    else:
        qualify(args.root.resolve(), args.case)

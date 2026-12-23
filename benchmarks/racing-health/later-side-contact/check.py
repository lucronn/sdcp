"""Rebuild the package and independently replay every published road and first-contact measurement."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'racing-side-clearance'
os.environ['SDCP_CLEARANCE_STUDY'] = HERE.name
sys.path.insert(0, str(PARENT))
from verify import fetch, read, unpack_archive
from courses import build
from replay_pairs import replay_pairs


def check(root):
    players = replay_pairs(root, HERE, 'racing-contact-time-trials')
    subprocess.run([sys.executable, HERE/'first_choices.py', root, players, '--check'], check=True)

    older = root/'earlier'
    older.mkdir()
    build(older/'players', PARENT)
    for road, entry in read(PARENT/'archives.json')['primary'].items():
        archive = older/(road+'.tar.zst')
        fetch(entry['url'], archive)
        unpack_archive(entry, archive, older/road)
    subprocess.run([sys.executable, HERE/'projected.py', older, older/'players', '--check'], check=True)
    stock = root/'other-games'
    stock.mkdir()
    previous = read(HERE.parent/'next-program-clearance/archives.json')['stock']
    for name in ('blarglike', 'cavebots', 'asteroid_capitalist'):
        entry = previous[name]
        archive = stock/(name+'.tar.zst')
        fetch(entry['url'], archive)
        unpack_archive(entry, archive, stock/name)
    subprocess.run([sys.executable, HERE/'other_games.py', stock, players, '--check'], check=True)
    subprocess.run([sys.executable, HERE/'selection.py', '--check'], check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    check(cli.parse_args().directory.resolve())

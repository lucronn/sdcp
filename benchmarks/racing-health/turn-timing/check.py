"""Rebuild the timing-only driver and reproduce all twenty race pairs and their earlier cameras."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HISTORY = HERE.parent / 'later-side-contact'
os.environ['SDCP_CLEARANCE_STUDY'] = HERE.name
sys.path.insert(0, str(HERE.parent / 'racing-side-clearance'))
from replay_pairs import fetch, read, replay_pairs, unpack_archive
from courses import build


def check(root):
    players = replay_pairs(root, HERE, 'racing-turn-timing-trials')
    reference = root / 'previous'
    stock = root / 'other-games'
    stock.mkdir()
    downloads = []
    prior = read(HISTORY / 'archives.json')
    for group, entries in prior.items():
        folder = reference / group
        folder.mkdir(parents=True)
        downloads.extend((folder, name, entry) for name, entry in entries.items())
    stock_records = read(HERE.parent / 'next-program-clearance/archives.json')['stock']
    downloads.extend((stock, name, stock_records[name]) for name in ('blarglike','cavebots','asteroid_capitalist'))
    def restore(job):
        folder, name, record = job
        archive = folder / (name + '.tar.zst')
        fetch(record['url'], archive)
        unpack_archive(record, archive, folder / name)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, downloads))
    build(reference/'players', HISTORY)
    for args in ([HERE/'original_turns.py', reference, players], [HERE/'earlier_directions.py', reference, reference/'players'],
                 [HISTORY/'other_games.py', stock, players, '--study', HERE],
                 [HISTORY/'first_choices.py', root, players, '--study', HERE], [HERE/'reply_times.py', root],
                 [HERE/'outcome.py']):
        subprocess.run([sys.executable, *args, '--check'], check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('directory', type=Path)
    check(cli.parse_args().directory.resolve())

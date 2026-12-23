"""Rebuild both notebooks and reproduce the 29 pairs, stripe comparisons and original cameras."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
os.environ['SDCP_CLEARANCE_STUDY'] = HERE.name
sys.path.insert(0, str(HEALTH / 'racing-side-clearance'))
from replay_pairs import fetch, read, replay_pairs, unpack_archive


def check(root):
    players = replay_pairs(root, HERE, 'racing-preserve-stripe-trials')
    previous = root / 'originals'
    jobs = []
    originals = read(HEALTH / 'keep-turn-direction/archives.json')
    for case, (group, _) in read(HEALTH / 'later-up-or-right/suite.json')['roads'].items():
        dest = previous / group
        dest.mkdir(parents=True, exist_ok=True)
        jobs.append((dest, case, originals[group][case]))
    jobs.append((previous / 'primary', 'open6', originals['primary']['open6']))
    stock = root / 'stock'
    stock.mkdir()
    public = read(HEALTH / 'next-program-clearance/archives.json')['stock']
    jobs.extend((stock, n, public[n]) for n in ('blarglike', 'cavebots', 'asteroid_capitalist'))

    def restore(job):
        folder, name, asset = job
        archive = folder / (name + '.tar.zst')
        fetch(asset['url'], archive)
        unpack_archive(asset, archive, folder / name)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, jobs))
    hex_archive = root / 'hextris.tar.zst'
    fetch(
        read(HEALTH.parent / 'rotating-hexagon/thumbnail/archives.json')['assets']['cameras']['url'],
        hex_archive,
    )
    commands = (
        [HERE / 'registered_choices.py', previous, players],
        [HEALTH / 'keep-turn-direction/other_games.py', stock, hex_archive, players, '--study', HERE],
        [HERE / 'stripe_decisions.py', root, players],
        [HEALTH / 'turn-timing/reply_times.py', root, '--study', HERE],
        [HERE / 'same_road.py', previous, root],
        [HERE / 'outcome.py'],
    )
    for command in commands:
        subprocess.run([sys.executable, *command, '--check'], check=True)


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())

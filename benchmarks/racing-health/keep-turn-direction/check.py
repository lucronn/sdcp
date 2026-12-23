"""Reconstruct the notebook, all native races, policy choices and pictured scores."""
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
    players = replay_pairs(root, HERE, 'racing-turn-direction-trials')
    earlier = root / 'earlier'
    stock = root / 'stock'
    stock.mkdir()
    requests = []
    for group, assets in read(HEALTH / 'turn-timing/archives.json').items():
        out = earlier / group
        out.mkdir(parents=True)
        requests.extend((out, name, data) for name, data in assets.items())
    wide = root / 'wide'
    for group, assets in read(HEALTH / 'later-side-contact/archives.json').items():
        out = wide / group
        out.mkdir(parents=True)
        requests.extend((out, name, data) for name, data in assets.items())
    published = read(HEALTH / 'next-program-clearance/archives.json')['stock']
    requests.extend((stock, n, published[n]) for n in ('blarglike','cavebots','asteroid_capitalist'))

    def restore(item):
        folder, name, data = item
        archive = folder / (name + '.tar.zst')
        fetch(data['url'], archive)
        unpack_archive(data, archive, folder / name)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, requests))
    hex_archive = root / 'hextris.tar.zst'
    fetch(read(HEALTH.parent / 'rotating-hexagon/thumbnail/archives.json')['assets']['cameras']['url'], hex_archive)
    for args in ([HERE / 'previous_roads.py', earlier, players], [HERE / 'other_games.py', stock, hex_archive, players],
                 [HERE / 'pictured_turns.py', root, players], [HERE / 'wide_driver.py', wide, root, earlier],
                 [HEALTH / 'later-side-contact/first_choices.py', root, players, '--study', HERE],
                 [HEALTH / 'turn-timing/reply_times.py', root, '--study', HERE], [HERE / 'outcome.py']):
        subprocess.run([sys.executable, *args, '--check'], check=True)


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve())

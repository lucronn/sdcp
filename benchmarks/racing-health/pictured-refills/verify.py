"""Rebuild both notebooks, replay every downloaded race request and compare the scorecards."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from study import COURSES, HERE
from pair import build, read
from race_archives import unpack_archive


def verify(root, archives):
    root.mkdir(parents=True, exist_ok=False)
    players = root / 'players'
    build(players, HERE)
    manifest = read(HERE / 'archives.json')
    for road in COURSES:
        item = manifest[road]
        archive = (archives or root) / (road + '.tar.zst')
        if archives is None:
            with urlopen(item['url'], timeout=120) as response, archive.open('wb') as file:
                shutil.copyfileobj(response, file)
        folder = root / road
        unpack_archive(item, archive, folder)
        for name in ('release', 'trial', 'kit'):
            (folder / name).symlink_to(players / name, target_is_directory=True)
        for role in ('release', 'trial'):
            result = folder / (role + '-audit.json')
            original = read(result)
            subprocess.run([sys.executable, HERE / 'study.py', folder, road, '--audit', role], check=True)
            assert read(result) == original
        print(road, 'verified', flush=True)
    subprocess.run([sys.executable, HERE / 'results.py', root, '--check'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--local-archives', type=Path)
    args = parser.parse_args()
    verify(args.root.resolve(), args.local_archives.resolve() if args.local_archives else None)

"""Rebuild both notebooks, replay every downloaded race request and compare the scorecards."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from study import COURSES, HERE
from pair import build, read
from race_archives import unpack_archive


def verify_capture(root, players, batch, item, archives=None):
    road = 'f' if batch in ('mac-f', 'f-repeat') else batch
    archive = (archives or root) / (batch + '.tar.zst')
    if archives is None:
        with urlopen(item['url'], timeout=120) as response, archive.open('wb') as file:
            shutil.copyfileobj(response, file)
    folder = root / batch
    unpack_archive(item, archive, folder)
    for name in ('release', 'trial', 'kit'):
        (folder / name).symlink_to(players / name, target_is_directory=True)
    for role in ('release', 'trial'):
        result = folder / (role + '-audit.json')
        original = read(result)
        subprocess.run([sys.executable, HERE / 'study.py', folder, road, '--audit', role], check=True)
        assert read(result) == original
    print(batch, 'verified', flush=True)


def verify(root, archives):
    root.mkdir(parents=True, exist_ok=False)
    players = root / 'players'
    build(players, HERE)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(players / name) for name in ('trial', 'kit')))
    subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', HERE, '-p', 'test_refill_strip.py'],
                   cwd=players / 'trial', env=env, check=True)
    manifest = read(HERE / 'archives.json')
    for batch in (*COURSES, 'mac-f', 'f-repeat'):
        verify_capture(root, players, batch, manifest[batch], archives)
    subprocess.run([sys.executable, HERE / 'mac_result.py', root / 'f', root / 'mac-f', '--check'], check=True)
    subprocess.run([sys.executable, HERE / 'repeat.py', root / 'f-repeat', root / 'mac-f', '--check'], check=True)
    for script in ('results.py', 'compare_controls.py'):
        subprocess.run([sys.executable, HERE / script, root, '--check'], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--local-archives', type=Path)
    args = parser.parse_args()
    verify(args.root.resolve(), args.local_archives.resolve() if args.local_archives else None)

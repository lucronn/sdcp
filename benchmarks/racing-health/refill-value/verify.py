"""Rebuild the exact notebooks and replay the registered races from their public archives."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from study import build, COURSES, HERE, PARENT, ROLES
from pair import read
from race_archives import unpack_archive


def verify_capture(root, players, batch, entry, archives=None):
    bundle = (archives or root) / (batch + '.tar.zst')
    if archives is None:
        with urlopen(entry['url'], timeout=120) as response, bundle.open('wb') as target:
            shutil.copyfileobj(response, target)
    folder = root / batch
    unpack_archive(entry, bundle, folder)
    for role in (*ROLES, 'kit'):
        (folder / role).symlink_to(players / role, target_is_directory=True)
    road = 'f' if batch == 'mac-f' else batch
    for role in ROLES:
        receipt = folder / (role + '-audit.json')
        original = read(receipt)
        subprocess.run([sys.executable, HERE / 'study.py', folder, road, '--audit', role], check=True)
        assert read(receipt) == original
    print(batch, 'verified', flush=True)


def verify(root, archives):
    root.mkdir(parents=True, exist_ok=False)
    players = root / 'players'
    build(players)
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(players / n) for n in ('trial','kit')))
    for folder, pattern in ((PARENT, 'test_refill_strip.py'), (HERE, 'test_refill_value.py')):
        subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', folder, '-p', pattern],
                       cwd=players / 'trial', env=env, check=True)
    manifest = read(HERE / 'archives.json')
    for batch in (*COURSES, 'mac-f'):
        verify_capture(root, players, batch, manifest[batch], archives)
    for script in ('steering.py', 's_contact.py'):
        subprocess.run([sys.executable, HERE / script, root, players, '--check'], check=True)
    for script in ('results.py', 'mac_result.py'):
        subprocess.run([sys.executable, HERE / script, root, '--check'], check=True)
    subprocess.run([sys.executable, HERE / 'all_lives.py', root, players, '--check'], check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('--local-archives', type=Path)
    args = cli.parse_args()
    verify(args.root.resolve(), args.local_archives.resolve() if args.local_archives else None)

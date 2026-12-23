"""Rebuild three opening notebooks and replay the original and intervened participant cameras."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from register import register
from race import HERE, HEALTH, ROAD, build_all, read
from race_archives import unpack_archive


def fetch(row, parent, name):
    archive = parent / (name + '.tar.zst')
    with urlopen(row['url'], timeout=120) as response, archive.open('xb') as out:
        shutil.copyfileobj(response, out)
    folder = parent / name
    unpack_archive(row, archive, folder)
    return folder


def verify(root):
    root.mkdir()
    builds = build_all(root)
    assert builds == read(HERE / 'builds.json')
    prior = read(HEALTH / 'next-program-clearance/archives.json')['unseen'][ROAD]
    original = fetch(prior, root, 'original') / (ROAD + '-trial')
    assert register(original) == read(HERE / 'choice.json')
    records = read(HERE / 'archives.json')
    assert set(records['first']) == set(builds)
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    assert set(records) == ({'first','repeat'} if repeats else {'first'})
    assert set(records.get('repeat', {})) == set(repeats)

    def replay(item):
        group, case, entry = item
        folder = fetch(entry, root/group, case)
        for name in ('kit','player'):
            (folder/name).symlink_to(root/('pin-' + case)/name, target_is_directory=True)
        path = folder/'player-audit.json'
        actual = read(path)
        subprocess.run([sys.executable, HERE/'race.py', folder, case, '--audit'], check=True)
        assert actual == read(path)
        print(group, case, actual['matched'], 'controls replayed', flush=True)

    for group in records:
        (root/group).mkdir()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(replay, [(g, c, row) for g, cases in records.items() for c, row in cases.items()]))
    cmd = [sys.executable, HERE/'outcome.py', root, original, root/'pin-control/player', root/'base/kit', '--check']
    subprocess.run(cmd, check=True)
    subprocess.run([sys.executable,HERE/"picture.py",original,root/"pin-control/player",root/"base/kit","--check"],check=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    verify(cli.parse_args().root.resolve())

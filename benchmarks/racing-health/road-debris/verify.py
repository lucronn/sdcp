"""Rebuild the entrants and independently replay the public first attempts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

from race import COURSES, HERE, PROBES, REPEATS, RESERVE, build, build_case, read, substitution
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from race_archives import unpack_archive
from urllib.request import urlopen


def download(root, name, entry):
    archive = root / (name + '.tar.zst')
    with urlopen(entry['url'], timeout=120) as response, archive.open('wb') as output:
        shutil.copyfileobj(response, output)
    unpack_archive(entry, archive, root / name)


def prepare(root):
    root.mkdir()
    players = root / 'players'
    build(players, HERE)
    base = root / 'diagnostic-source'
    base.mkdir()
    shutil.copytree(players / 'release', base / 'source')
    (base / 'kit').symlink_to(players / 'kit', target_is_directory=True)
    for patch in (RESERVE / 'planner.patch', RESERVE / 'committed-return/other.patch'):
        subprocess.run(['patch', '-p1', '-i', patch], cwd=base / 'source', check=True)
    ids = read(HERE / 'diagnostics.json')
    for case in PROBES:
        assert build_case(base, root / 'diagnostics' / case, case, substitution) == ids[case]
    download(root, 'prior', read(RESERVE / 'committed-return/archives.json')['s'])
    subprocess.run([sys.executable, HERE / 'choices.py', root / 'prior/s-other', base / 'source',
                    base / 'kit', players / 'trial', '--check'], check=True)
    subprocess.run([sys.executable, HERE / 'check_install.py', players / 'trial.ipynb',
                    root / 'installed', players / 'trial', players / 'kit'], check=True)
    return players


def verify_games(root):
    players = root / 'players'
    linux = root / 'linux'
    linux.mkdir()
    manifest = read(HERE / 'archives.json')

    def check(name):
        case = REPEATS.get(name, name)
        download(linux, name, manifest[name])
        folder = linux / name
        (folder / 'kit').symlink_to(players / 'kit', target_is_directory=True)
        roles = ('player',) if case in PROBES else ('release', 'trial')
        for role in roles:
            source = root / 'diagnostics' / case if role == 'player' else players
            (folder / role).symlink_to(source / role, target_is_directory=True)
            receipt = folder / (role + '-audit.json')
            original = read(receipt)
            subprocess.run([sys.executable, HERE / 'race.py', folder, 's' if role == 'player' else name,
                            '--audit', role], check=True)
            assert read(receipt) == original
        print(name, 'reproduced', flush=True)

    with ThreadPoolExecutor(max_workers=2) as workers:
        assert set(manifest) == {*COURSES,*PROBES,*REPEATS}
        list(workers.map(check, manifest))
    subprocess.run([sys.executable, HERE / 'measure.py', linux, root / 'prior/s-other', players, '--check'], check=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    a = p.parse_args()
    root = a.root.resolve()
    prepare(root)
    verify_games(root)

"""Rebuild the package and independently replay every published road and first-contact measurement."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'racing-side-clearance'
os.environ['SDCP_CLEARANCE_STUDY'] = HERE.name
sys.path.insert(0, str(PARENT))
from verify import BASE, fetch, package, read, unpack_archive
from courses import build
from compare import GROUPS


def check(root):
    root.mkdir()
    players = root/'players'
    build(players, HERE)
    parent_release = read(HERE/'release.json')
    parent_tar = root/'parent.tar.gz'
    fetch(BASE + parent_release['release'] + '/practice-source.tar.gz', parent_tar)
    rebuilt = package(parent_tar, players/'kit', root/'portable')
    assert rebuilt == read(HERE/'package.json')
    for name, key in [('sdcp-contest.ipynb','notebook'), ('practice-source.tar.gz','source')]:
        dest = root/name
        fetch(BASE+'racing-contact-time-trials/'+name, dest)
        with dest.open('rb') as stream:
            assert file_digest(stream, 'sha256').hexdigest() == rebuilt[key]

    records = read(HERE/'archives.json')
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    groups = {g: roads for g, roads in GROUPS.items() if (HERE/(g+'.json')).exists()}
    names = {**groups, **{g+'-repeat': roads for g, roads in repeats.items()}}
    assert records.keys() == names.keys() and all(set(records[g]) == set(names[g]) for g in names)

    def restore(job):
        group, road, entry = job
        archive = root/group/(road+'.tar.zst')
        fetch(entry['url'], archive)
        race = root/group/road
        unpack_archive(entry, archive, race)
        for name in ('release','trial','kit'):
            (race/name).symlink_to(players/name, target_is_directory=True)
        for role in ('release','trial'):
            audit = race/(role+'-audit.json')
            prior = read(audit)
            subprocess.run([sys.executable,PARENT/'courses.py',race,road,'--audit',role],check=True)
            assert read(audit) == prior
        print(group,road,'both notebooks reproduced',flush=True)

    for group in records:
        (root/group).mkdir()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(restore, [(g,n,row) for g,roads in records.items() for n,row in roads.items()]))
    for group in groups:
        cmd = [sys.executable, PARENT/'compare.py', root/group, group, '--check']
        if group in repeats:
            subprocess.run([*cmd, '--first'], check=True)
            cmd.extend(['--repeat', root/(group+'-repeat')])
        subprocess.run(cmd, check=True)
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

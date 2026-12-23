"""Rebuild the pinned package and replay every native race from its published archive."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import subprocess
import sys

PARENT = Path(__file__).resolve().parent
from verify import BASE, fetch, package, read, unpack_archive
from courses import HERE as ACTIVE, build
from compare import GROUPS


def replay_pairs(root, study, tag):
    assert study == ACTIVE
    root.mkdir()
    players = root/'players'
    build(players, study)
    parent_release = read(study/'release.json')
    parent_tar = root/'parent.tar.gz'
    fetch(BASE + parent_release['release'] + '/practice-source.tar.gz', parent_tar)
    rebuilt = package(parent_tar, players/'kit', root/'portable')
    assert rebuilt == read(study/'package.json')
    for name, key in [('sdcp-contest.ipynb','notebook'), ('practice-source.tar.gz','source')]:
        dest = root/name
        fetch(BASE+tag+'/'+name, dest)
        with dest.open('rb') as stream:
            assert file_digest(stream, 'sha256').hexdigest() == rebuilt[key]

    records = read(study/'archives.json')
    repeats = read(study/'repeats.json') if (study/'repeats.json').exists() else {}
    groups = {g: roads for g, roads in GROUPS.items() if (study/(g+'.json')).exists()}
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
    return players

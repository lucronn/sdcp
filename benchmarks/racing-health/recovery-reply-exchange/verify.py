"""Rebuild the two drivers and replay every archived camera and accepted reply."""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from exchange import CASES, HERE, PARENTS, ROADS, ROLES, SCRIPTS, SUITE, build_parents, prepare_case, read
from race_archives import unpack_archive


def fetch(row, directory, name):
    archive = directory / (name+'.tar.zst')
    with urlopen(row['url'],timeout=120) as response, archive.open('xb') as out:
        shutil.copyfileobj(response,out)
    folder = directory / name
    unpack_archive(row,archive,folder)
    return folder


def pin(root, source, case):
    out = root / case
    out.mkdir()
    (out/'kit').symlink_to(source/'kit',target_is_directory=True)
    for role in ROLES:
        shutil.copytree(source/role,out/role,ignore=shutil.ignore_patterns('__pycache__','*.so'))
        shutil.copyfile(source/(role+'.ipynb'),out/(role+'.ipynb'))
    assert prepare_case(out,case)==read(HERE/'builds.json')[case]
    return out


def audit(folder, players, case, script):
    for part in (*ROLES,'kit'):
        link = folder/part
        if link.is_symlink():
            assert link.resolve()==(players/part).resolve()
        else:
            link.symlink_to(players/part,target_is_directory=True)
    for role in ROLES:
        path = folder/(role+'-audit.json')
        recorded = read(path)
        subprocess.run([sys.executable,script,folder,case,'--audit',role],check=True)
        assert read(path)==recorded
    print(case, 'both recorded notebooks reproduced',flush=True)


def verify(root):
    root.mkdir()
    players = root/'players'
    build_parents(players,PARENTS)
    captures = read(HERE/'archives.json')
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    assert set(captures['first'])==set(CASES) and set(captures.get('repeat',{}))==set(repeats)
    assert set(captures)==({'first','repeat'} if repeats else {'first'})
    for group in captures:
        (root/group).mkdir()
    pins = {case:pin(root,players,case) for case in CASES}
    previous = root/'originals'
    previous.mkdir()
    parent_runner = PARENTS.parent / SUITE['parent_runner'] if 'parent_runner' in SUITE else PARENTS / 'courses.py'
    if 'parent_runner' in SUITE:
        os.environ['SDCP_CLEARANCE_STUDY'] = PARENTS.name
    original_archives = read(PARENTS/'archives.json')
    items = []
    for road,(group,_) in ROADS.items():
        dest = previous/group
        dest.mkdir(exist_ok=True)
        items.append((original_archives[group][road],dest,road,players,parent_runner))
    for group, rows in captures.items():
        items.extend((row,root/group,case,pins[case],SCRIPTS/'exchange.py') for case,row in rows.items())
    def one(item):
        row,parent,name,player,script = item
        audit(fetch(row,parent,name), player,name,script)
    with ThreadPoolExecutor(2) as workers:
        list(workers.map(one,items))
    subprocess.run([sys.executable,SCRIPTS/'outcome.py',root,previous,players,'--check'],check=True)
    if SUITE['verify_pictured_paths']:
        subprocess.run([sys.executable,SCRIPTS/'pictured_paths.py',previous,players,'--check'],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())

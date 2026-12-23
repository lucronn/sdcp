"""Rebuild the eight pinned entrants and replay each original participant recording."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from race import HERE, HEALTH, build_case, pins, read, stage, substitution
from race_archives import unpack_archive


def fetch(row, root, name):
    archive=root/(name+'.tar.zst')
    with urlopen(row['url'],timeout=120) as response, archive.open('xb') as out:
        shutil.copyfileobj(response,out)
    unpack_archive(row,archive,root/name)


def verify(root):
    root.mkdir()
    base=root/'base'
    stage(base,notebook_release=pins())
    prior=read(HEALTH/'road-debris/low-health/regression-archives.json')['z3']
    fetch(prior,root,'prior')
    original=root/'prior/z3-trial'
    trace=root/'trace.json'
    subprocess.run([sys.executable,HERE/'trace.py',original,base/'source',base/'kit',trace],check=True)
    subprocess.run([sys.executable,HERE/'choices.py',trace,'--check'],check=True)
    builds=read(HERE/'builds.json')
    for case,expected in builds.items():
        assert build_case(base,root/('player-'+case),case,substitution)==expected
    attempts=read(HERE/'archives.json')
    for group in attempts:
        (root/group).mkdir()
    def audit(job):
        group,case,row=job
        parent=root/group
        fetch(row,parent,case)
        folder=parent/case
        for item in ('player','kit'):
            (folder/item).symlink_to(root/('player-'+case)/item,target_is_directory=True)
        recorded=read(folder/'player-audit.json')
        subprocess.run([sys.executable,HERE/'race.py',folder,case,'--audit'],check=True)
        assert read(folder/'player-audit.json')==recorded
        print(group,case,'original controls and camera replayed',flush=True)
    with ThreadPoolExecutor(max_workers=2) as workers:
        list(workers.map(audit,[(g,c,row) for g,entries in attempts.items() for c,row in entries.items()]))
    subprocess.run([sys.executable,HERE/'score_runs.py',root,original,base/'source',base/'kit','--check'],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    verify(p.parse_args().root.resolve())

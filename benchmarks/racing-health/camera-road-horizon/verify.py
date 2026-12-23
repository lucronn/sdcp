"""Rebuild the frozen entrant, replay the public captures and reproduce the selection."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from courses import HERE,HEALTH,PRIMARY,REMAINING,build
from pair import read
from race_archives import unpack_archive
from release_package import package

BASE='https://github.com/lucronn/sdcp/releases/download/'


def download(url,path):
    with urlopen(url,timeout=120) as response,path.open('xb') as dest:
        shutil.copyfileobj(response,dest)


def audit(root,players,records,group):
    base=root/group
    base.mkdir()
    def one(item):
        name,row=item
        archive=base/(name+'.tar.zst')
        download(row['url'],archive)
        case=base/name
        unpack_archive(row,archive,case)
        if group!='stock':
            for role in ('kit','release','trial'):
                (case/role).symlink_to(players/role,target_is_directory=True)
            for role in ('release','trial'):
                receipt=case/(role+'-audit.json')
                original=read(receipt)
                subprocess.run([sys.executable,HERE/'courses.py',case,name,'--audit',role],check=True)
                assert original==read(receipt)
        print(group,name,'verified',flush=True)
    with ThreadPoolExecutor(2) as workers:
        list(workers.map(one,records.items()))


def verify(root):
    root.mkdir()
    players=root/'players';build(players,HERE)
    pins=read(HERE/'release.json')
    parent=root/'parent.tar.gz'
    download(BASE+pins['release']+'/practice-source.tar.gz',parent)
    portable=root/'portable'
    rebuilt=package(parent,players/'kit',portable)
    assert rebuilt==read(HERE/'package.json')
    for name,key in [('trial.ipynb','notebook'),('practice-source.tar.gz','source')]:
        path=root/name
        download(BASE+'racing-camera-horizon-records/'+name,path)
        with path.open('rb') as stream:assert file_digest(stream,'sha256').hexdigest()==rebuilt[key]
    archives=read(HERE/'archives.json')
    repeats=read(HERE/'repeat-registration.json') if (HERE/'repeat-registration.json').exists() else {}
    groups={'familiar':PRIMARY,'unseen':REMAINING,'stock':('asteroid_capitalist','blarglike','cavebots','saves')}
    groups.update({g+'-repeat':names for g,names in repeats.items()})
    assert set(groups)==set(archives)
    for g,names in groups.items():
        assert set(names)==set(archives[g])
        audit(root,players,archives[g],g)
    for g in ('familiar','unseen'):
        cmd=[sys.executable,HERE/'scoring.py',root/g,g,'--check']
        if g in repeats:
            subprocess.run([*cmd,'--first'],check=True)
            cmd+=['--repeat-root',root/(g+'-repeat')]
        subprocess.run(cmd,check=True)
    prior=root/'previous'
    before=read(HEALTH/'three-racing-crashes/traffic/crossings/archives.json')
    for group,n in [('primary','z3'),('primary','t'),('regression','v')]:
        base=prior/group
        base.mkdir(parents=True,exist_ok=True)
        row=before[group][n]
        archive=base/(n+'.tar.zst')
        download(row['url'],archive)
        unpack_archive(row,archive,base/n)
    subprocess.run([sys.executable,HERE/'horizon.py',prior,players/'release',players/'kit','--check'],check=True)
    subprocess.run([sys.executable,HERE/'steering.py',root,prior/'primary/z3/z3-trial','--check'],check=True)
    subprocess.run([sys.executable,HERE/'verify_stock.py',root/'stock',players,'--check'],check=True)
    subprocess.run([sys.executable,HERE/'coverage.py',root,players/'trial',players/'kit','--check'],check=True)
    subprocess.run([sys.executable,HERE/'qualification.py','--check'],check=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    verify(p.parse_args().root.resolve())

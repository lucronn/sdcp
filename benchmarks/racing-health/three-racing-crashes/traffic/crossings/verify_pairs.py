"""Rebuild both racing entrants and independently re-read the published practice games."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from courses import HERE, HEALTH, PRIMARY, REMAINING, build
from pair import read
from race_archives import unpack_archive
from release_package import package


def archive(root,name,row):
    path=root/(name+'.tar.zst')
    with urlopen(row['url'],timeout=120) as response, path.open('xb') as stream:
        shutil.copyfileobj(response,stream)
    unpack_archive(row,path,root/name)


def audit_group(root,players,group):
    rows=read(HERE/'archives.json')[group]
    phase=group.removesuffix('-repeat')
    names=(read(HERE/'repeat-registration.json')[phase] if group.endswith('-repeat') else
           PRIMARY if group=='primary' else REMAINING)
    assert set(rows)==set(names)
    folder=root/group
    folder.mkdir()
    def replay(name):
        archive(folder,name,rows[name])
        case=folder/name
        for role in ('kit','release','trial'):
            (case/role).symlink_to(players/role,target_is_directory=True)
        for role in ('release','trial'):
            original=read(case/(role+'-audit.json'))
            subprocess.run([sys.executable,HERE/'courses.py',case,name,'--audit',role],check=True)
            assert read(case/(role+'-audit.json'))==original
        print(name,'both original records matched',flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(replay,names))
    repeats=(HERE/'repeat-registration.json').exists() and phase in read(HERE/'repeat-registration.json')
    if group.endswith('-repeat'):
        subprocess.run([sys.executable,HERE/'scoring.py',root/phase,phase,'--repeat-root',folder,'--check'],check=True)
    else:
        subprocess.run([sys.executable,HERE/'scoring.py',folder,phase,'--check',*(['--first'] if repeats else [])],check=True)


def verify(root):
    root.mkdir()
    players=root/'players'
    build(players,HERE)
    pins=read(HERE/'release.json')
    path=root/'prior.tar.gz'
    with urlopen('https://github.com/lucronn/sdcp/releases/download/'+pins['release']+'/practice-source.tar.gz',timeout=120) as response, path.open('xb') as stream:
        shutil.copyfileobj(response,stream)
    assert package(path,players/'kit',root/'portable')==read(HERE/'package.json')
    base='https://github.com/lucronn/sdcp/releases/download/racing-scoring-crossings-records/'
    for filename,local in [('trial.ipynb','sdcp-contest.ipynb'),('practice-source.tar.gz','practice-source.tar.gz')]:
        with urlopen(base+filename,timeout=120) as response:
            assert response.read()==(root/'portable'/local).read_bytes()
    for group in ('primary','regression'):
        if (HERE/(group+'.json')).exists():
            audit_group(root,players,group)
            if group+'-repeat' in read(HERE/'archives.json'):
                audit_group(root,players,group+'-repeat')
    prior=read(HERE.parent/'archives.json')
    archive(root,'previous-z3',prior['primary']['z3'])
    archive(root,'previous-t',prior['primary-repeat']['t'])
    archive(root,'single-reply',read(HERE.parents[1]/'archives.json')['first']['life1'])
    subprocess.run([sys.executable,HERE/'camera.py',players/'release',players/'kit',
                    root/'previous-z3/z3-release',root/'previous-t/t-release','--check'],check=True)
    subprocess.run([sys.executable,HERE/'previous_pair.py',players/'trial',players/'kit',
                    root/'previous-z3/z3-trial',root/'previous-t/t-release','--check'],check=True)
    subprocess.run([sys.executable,HERE/'trajectories.py',root/'primary',root/'single-reply/z3-player',
                    '--check'],check=True)
    if (HERE/'v-camera.json').exists():
        subprocess.run([sys.executable,HERE/'road_v.py',root/'regression/v','--check'],check=True)
    if (HERE/'stock-results.json').exists():
        stock=root/'stock'
        stock.mkdir()
        for name,row in read(HERE/'archives.json')['stock'].items():
            archive(stock,name,row)
        subprocess.run([sys.executable,HERE/'verify_stock.py',stock,players,'--check'],check=True)
        subprocess.run([sys.executable,HERE/'qualification.py','--check'],check=True)
    primary=read(HERE/'primary.json')
    if not primary['passed']:
        assert rejection(primary)==read(HERE/'decision.json')


def rejection(primary):
    ids=read(HERE/'builds.json')
    assert not primary['passed']
    return dict(promoted=False,selected=ids['release']['notebook'],candidate=ids['trial']['notebook'],
                failed_checks=[name for name,passed in primary['checks'].items() if not passed],
                completed_groups=['primary'],totals=primary['totals'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    verify(p.parse_args().root.resolve())

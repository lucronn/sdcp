"""Rebuild the contestants, replay the Linux recordings and independently reproduce the scores."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen
from courses import HERE, HEALTH, PRIMARY, REMAINING, build
from pair import read
from race_archives import unpack_archive
from release_package import package

BASE = 'https://github.com/lucronn/sdcp/releases/download/'
sys.path.insert(0, str(HERE/'recovery'))
from cross import CASES, first, substitution


def download(url, path):
    with urlopen(url,timeout=120) as response, path.open('xb') as out:
        shutil.copyfileobj(response,out)


def fetch(parent, name, row):
    archive=parent/(name+'.tar.zst')
    download(row['url'],archive)
    folder=parent/name
    unpack_archive(row,archive,folder)
    return folder


def replay(root):
    root.mkdir()
    players=root/'players'
    build(players,HERE)
    pins=read(HERE/'release.json')
    parent=root/'source.tar.gz'
    download(BASE+pins['release']+'/practice-source.tar.gz',parent)
    portable=package(parent,players/'kit',root/'installed')
    assert portable==read(HERE/'package.json')
    for name,key in [('trial.ipynb','notebook'),('practice-source.tar.gz','source')]:
        path=root/name
        download(BASE+'racing-post-impact-records/'+name,path)
        with path.open('rb') as stream:
            assert file_digest(stream,'sha256').hexdigest()==portable[key]
    archives=read(HERE/'archives.json')
    previous=root/'previous'
    previous.mkdir()
    old=read(HEALTH/'right-turn-clearance/archives.json')['first']
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda n:fetch(previous,n,old[n]),('control',*CASES)))
    base=root/'diagnostics'
    base.mkdir()
    for local,actual in (('kit','kit'),('source','release')):
        (base/local).symlink_to(players/actual,target_is_directory=True)
    for name in CASES:
        identity=first.build_case(base,root/('cross-'+name),name,substitution)
        assert identity==read(HERE/'recovery/builds.json')[name]

    def audit(item):
        group,name,row=item
        folder=fetch(root/group,name,row)
        if group.startswith('cross'):
            for part in ('kit','player'):
                (folder/part).symlink_to(root/('cross-'+name)/part,target_is_directory=True)
            modes=[('player',[HERE/'recovery/cross.py',folder,name,'--audit'])]
        else:
            for part in ('kit','release','trial'):
                (folder/part).symlink_to(players/part,target_is_directory=True)
            modes=[(role,[HERE/'courses.py',folder,name,'--audit',role]) for role in ('release','trial')]
        for role,command in modes:
            receipt=folder/(role+'-audit.json')
            recorded=read(receipt)
            subprocess.run([sys.executable,*command],check=True)
            assert recorded==read(receipt)
        print(group,name,'replayed',flush=True)

    groups={'primary':PRIMARY,'cross':CASES}
    if (HERE/'remaining.json').exists():
        groups['remaining']=REMAINING
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    groups.update({g+'-repeat':names for g,names in repeats.items()})
    if (HERE/'recovery/repeats.json').exists():
        groups['cross-repeat']=read(HERE/'recovery/repeats.json')
    assert set(groups)==set(archives)
    for group,names in groups.items():
        assert set(names)==set(archives[group])
        (root/group).mkdir()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(audit,[(g,n,row) for g,rows in archives.items() for n,row in rows.items()]))
    for g in ('primary','remaining'):
        if g not in groups:continue
        command=[sys.executable,HERE/'compare.py',root/g,g,'--check']
        if g in repeats:
            subprocess.run([*command,'--first'],check=True)
            command.extend(['--repeat',root/(g+'-repeat')])
        subprocess.run(command,check=True)
    subprocess.run([sys.executable,HERE/'recovery/outcome.py',root,previous,players/'release',players/'kit','--check'],check=True)
    subprocess.run([sys.executable,HERE/'readings.py',previous,players/'trial',players/'kit','--check'],check=True)
    subprocess.run([sys.executable,HERE/'same_camera.py',previous/'control/holdout4-player',players/'trial',
                    players/'kit',HERE/'target-replay.json','--check'],check=True)
    for path in sorted(HERE.glob('events-*.json')):
        road=path.stem.removeprefix('events-')
        group='primary-repeat' if road in repeats.get('primary',()) else 'primary'
        subprocess.run([sys.executable,HERE/'events.py',root/group/road/(road+'-trial'),players/'trial',
                        players/'kit',path,'--check'],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    replay(cli.parse_args().root.resolve())

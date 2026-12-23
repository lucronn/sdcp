"""Rebuild the tested notebooks, replay each accepted control and reproduce the side-clearance result."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from http.client import IncompleteRead
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from courses import HERE,PRIMARY
from compare import GROUPS
from pair import read
from race_archives import unpack_archive
from release_package import package

BASE='https://github.com/lucronn/sdcp/releases/download/'


def fetch(url, path):
    partial=path.with_suffix(path.suffix+'.partial')
    for attempt in range(3):
        try:
            with urlopen(url,timeout=120) as response,partial.open('xb') as out:
                shutil.copyfileobj(response,out)
            partial.replace(path)
            return
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as error:
            if isinstance(error,HTTPError) and error.code<500 and error.code not in (408,429):
                raise
            if attempt==2:
                raise
            time.sleep(2**attempt)
        finally:
            partial.unlink(missing_ok=True)


def rebuild(root):
    from courses import build
    root.mkdir()
    players=root/'players'
    build(players,HERE)
    pins=read(HERE/'release.json')
    parent=root/'parent.tar.gz'
    fetch(BASE+pins['release']+'/practice-source.tar.gz',parent)
    packaged=package(parent,players/'kit',root/'portable')
    assert packaged==read(HERE/'package.json')
    for name,key in (('trial.ipynb','notebook'),('practice-source.tar.gz','source')):
        path=root/name
        fetch(BASE+'racing-side-clearance-records/'+name,path)
        with path.open('rb') as stream:assert file_digest(stream,'sha256').hexdigest()==packaged[key]
    archives=read(HERE/'archives.json')
    groups={name:roads for name,roads in GROUPS.items() if (HERE/(name+'.json')).exists()}
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    groups.update({g+'-repeat':roads for g,roads in repeats.items()})
    if (HERE/'stock-results.json').exists():
        groups['stock']=('saves','blarglike','cavebots','asteroid_capitalist')
    assert 'primary' in groups and set(groups)==set(archives)
    def audit(item):
        group,road,entry=item
        archive=root/group/(road+'.tar.zst')
        fetch(entry['url'],archive)
        folder=root/group/road
        unpack_archive(entry,archive,folder)
        if group!='stock':
            for part in ('release','trial','kit'):
                (folder/part).symlink_to(players/part,target_is_directory=True)
            for role in ('release','trial'):
                path=folder/(role+'-audit.json')
                saved=read(path)
                subprocess.run([sys.executable,HERE/'courses.py',folder,road,'--audit',role],check=True)
                assert read(path)==saved
        print(group,road,'verified',flush=True)
    for group,items in groups.items():
        assert set(archives[group])==set(items)
        (root/group).mkdir()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(audit,[(g,n,entry) for g,rows in archives.items() for n,entry in rows.items()]))
    for group in GROUPS:
        if group not in groups:continue
        cmd=[sys.executable,HERE/'compare.py',root/group,group,'--check']
        if group in repeats:
            subprocess.run([*cmd,'--first'],check=True)
            cmd.extend(['--repeat',root/(group+'-repeat')])
        subprocess.run(cmd,check=True)
    for path in sorted(HERE.glob('events-*.json')):
        road=path.stem.removeprefix('events-')
        group=next(g for g,roads in GROUPS.items() if road in roads)
        folder=root/(group+'-repeat' if road in repeats.get(group,()) else group)/road/(road+'-trial')
        subprocess.run([sys.executable,HERE/'events.py',folder,players/'trial',players/'kit',path,'--check'],check=True)
    if (HERE/'prior-decisions.json').exists():
        directory=HERE.parent/'next-program-clearance'
        prior=read(directory/'archives.json')
        old_repeats=read(directory/'repeats.json')
        previous=root/'previous-cameras'
        def previous_race(item):
            group,name,entry=item
            parent=previous/group
            archive=parent/(name+'.tar.zst')
            fetch(entry['url'],archive)
            unpack_archive(entry,archive,parent/name)
        inputs=[]
        for g in ('primary','remaining','unseen'):
            for name in read(directory/(g+'.json'))['roads']:
                group=g+'-repeat' if name in old_repeats.get(g,[]) else g
                (previous/group).mkdir(parents=True,exist_ok=True)
                inputs.append((group,name,prior[group][name]))
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(previous_race,inputs))
        subprocess.run([sys.executable,HERE/'prior_decisions.py',previous,players,root/'same-cameras','--check'],check=True)
    # The fixed-camera inventory already fetched and verified the original race.
    original=root/'previous-cameras/unseen/open6/open6-trial'
    assert original.is_dir()
    subprocess.run([sys.executable,HERE/'same_camera.py',original,players/'trial',players/'kit',
                    HERE/'target-replay.json','--check'],check=True)
    group='primary-repeat' if 'open6' in repeats.get('primary',[]) else 'primary'
    from compare import steering
    current=root/group/'open6/open6-release'
    if read(current/'practice.json')['decision_grid']['unobserved_points']==0:
        path=steering(original,current)
        assert path['differing_pictures']==path['differing_requests']==0
    if 'stock' in groups:
        subprocess.run([sys.executable,HERE/'verify_stock.py',root/'stock',players,'--check'],check=True)
    subprocess.run([sys.executable,HERE/'qualification.py','--check'],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    rebuild(cli.parse_args().root.resolve())

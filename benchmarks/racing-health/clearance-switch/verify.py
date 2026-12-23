"""Rebuild the two drivers and replay every archived camera and accepted reply."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from http.client import IncompleteRead
from pathlib import Path
import shutil
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from switch import CASES, HERE, PARENTS, ROADS, ROLES, build_parents, prepare_case, read
from race_archives import unpack_archive


def fetch(row, directory, name):
    archive = directory / (name+'.tar.zst')
    partial = archive.with_suffix('.partial')
    for attempt in range(3):
        try:
            with urlopen(row['url'], timeout=120) as response, partial.open('xb') as out:
                shutil.copyfileobj(response, out)
            partial.replace(archive)
            break
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as error:
            if isinstance(error, HTTPError) and error.code < 500 and error.code not in (408, 429):
                raise
            if attempt == 2:
                raise
            time.sleep(2**attempt)
        finally:
            partial.unlink(missing_ok=True)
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
    original_archives = read(PARENTS/'archives.json')
    items = []
    for road in ROADS:
        items.append((original_archives['primary'][road],previous,road,players,PARENTS/'courses.py'))
    for group, rows in captures.items():
        items.extend((row,root/group,case,pins[case],HERE/'switch.py') for case,row in rows.items())
    def one(item):
        row,parent,name,player,script = item
        audit(fetch(row,parent,name), player,name,script)
    with ThreadPoolExecutor(2) as workers:
        list(workers.map(one,items))
    subprocess.run([sys.executable,HERE/'outcomes.py',root,previous,players,'--check'],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    verify(cli.parse_args().root.resolve())

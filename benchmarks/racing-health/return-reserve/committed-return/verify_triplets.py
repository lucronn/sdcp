"""Rebuild the three entrants, replay earlier controls and verify every first-attempt race."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import shutil
import sys

from triplets import HERE,ROLES,COURSES,build_players
sys.path.insert(0,str(HERE.parent))
from reproduce import restore,run,read
from assess import steering


def verify_players(root,earlier):
    root.mkdir()
    players=root/'players'
    build_players(players)
    for role in ('returning','other'):
        run(HERE/'check_rule.py',players/role,players/'kit',role)
    full=players/'full-price'
    shutil.copytree(players/'release',full)
    import subprocess
    subprocess.run(['patch','-p1','-i',HERE.parent/'planner.patch'],cwd=full,check=True)
    book=players/'full-price.ipynb'
    subprocess.run([sys.executable,'build_submission.py',book],cwd=full,check=True)
    assert sha256(book.read_bytes()).hexdigest()==read(HERE.parent/'builds.json')['trial']['notebook']
    if earlier is None:
        earlier=root/'original-roads';earlier.mkdir()
        source=read(HERE.parent.parent/'last-clear-turn/archives.json')
        names=read(HERE.parent/'archived.json')
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda n:restore(earlier,n,source[n]),names))
    run(HERE/'partition.py',earlier,players,full,'--check')
    run(HERE/'planners.py',earlier,players,'--check')
    return players


def verify_races(root,players):
    archive=read(HERE/'archives.json');races=root/'linux';races.mkdir()
    def audit(name):
        restore(races,name,archive[name])
        folder=races/name
        for entry in (*ROLES,'kit'):
            (folder/entry).symlink_to(players/entry,target_is_directory=True)
        for role in ROLES:
            output=folder/(role+'-audit.json')
            first=read(output)
            run(HERE/'triplets.py',folder,name,'--audit',role)
            assert read(output)==first
        print(name,'all three first attempts replayed',flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(audit,COURSES))
    run(HERE/'scores.py',races,players,'--check')


def verify_crossed_t(root):
    previous = root / 't-switches'
    previous.mkdir()
    archives = read(HERE.parent / 't-archives.json')
    for case, role in (('first-only', 'returning'), ('after-first', 'other')):
        restore(previous, case, archives[case])
        comparison = steering(previous / case / 't-player', root / 'linux/t' / ('t-' + role))
        assert comparison['differing_requests'] == comparison['differing_pictures'] == 0
        assert comparison['matched_prior_requests'] == 599 and comparison['matched_prior_pictures'] == 2396
        print(f'{role} matched all 599 controls and 2,396 camera pictures from {case}', flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--previous',type=Path)
    a=p.parse_args();root=a.root.resolve()
    players=verify_players(root,a.previous.resolve() if a.previous else None)
    verify_races(root,players)
    verify_crossed_t(root)

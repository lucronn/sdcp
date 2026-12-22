"""Build the two frozen entrants and play one registered comparison per Linux worker."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH/'racing-health/steering-timeline'))
from run import DOWNLOAD, digest, prepare, read
from prepare import fetch, verified

PARENT = DOWNLOAD+'one-racing-contact/'
SOURCE = 'f15bdf115b6f00b92cbe68dd0228a8ea3597491e17ec5072b9941d6dbfcdc9bb'
CASES = read(HERE/'courses.json')
ORIGINAL = read(HERE.parents[1]/'protocol.json')
IDS = read(HERE/'builds.json')
TESTS = (558,567)


def build(directory):
    return prepare(directory,source_url=PARENT+'practice-source.tar.gz',source_sha=SOURCE,
                   book_url=PARENT+'sdcp-contest.ipynb',study_dir=HERE,patch_file='manual.patch',
                   test_file='test_flight_manual.py',test_name='test_flight_manual.py',test_counts=TESTS)


def flight_kit(root,name):
    inputs = root/'flight-kit'
    inputs.mkdir()
    for package in ('gga','kaggle_evaluation'):
        shutil.copytree(root/'kit'/package,inputs/package)
    entry = 'flight.html'
    (inputs/'assets').mkdir()
    (inputs/'assets'/entry).write_bytes(verified(fetch(ORIGINAL['upstream']+'index.html'),ORIGINAL['game_sha256'],entry))
    case = CASES[name]
    if name == 'author':
        source = read(HERE.parent/'protocol.json')
        manual = verified(fetch(source['readme']),source['readme_sha256'],'author README').decode()
        assert case['controls'] in manual
    game = dict(title='Practice flight',genre='arcade',entry=entry,published=False,
                controls=case['controls'],description=case['description'])
    (inputs/'games.json').write_text(json.dumps(dict(default_minutes=.75,default_viewport=[800,600],games={'flight':game})))
    return inputs


def play(root,name):
    assert platform.system()=='Linux' and platform.machine()=='x86_64'
    pins = build(root)
    first = 'release' if name=='stock' else CASES[name]['first']
    kit = root/'kit' if name=='stock' else flight_kit(root,name)
    schedule = []
    for role in (first,'trial' if first=='release' else 'release'):
        source, book = root/role,root/(role+'.ipynb')
        folder = root/(name+'-'+role)
        if name=='stock':
            command = ['practice_notebook.py',book,folder,'--official',kit,'--games','all',
                       '--minutes','.5','--practice-date','2026-07-23','--reuse-tool-catalog','--hash-frames']
        else:
            case = CASES[name]
            command = [BENCH/'unfamiliar-paddle/play.py',source,kit,book,folder,'flight','--minutes','.75',
                       '--day',case['day'],'--seed-salt',case['salt']]
        started = time.monotonic_ns()
        with (root/(role+'-game.log')).open('x') as out:
            subprocess.run([sys.executable,*command],cwd=source,check=True,stdout=out,stderr=subprocess.STDOUT,
                           env={**os.environ,'PYTHONPATH':str(kit)})
        schedule.append(dict(role=role,start=started,end=time.monotonic_ns()))
    assert all(digest(root/'kit'/f)==sha for f,sha in pins['files'].items())
    if name!='stock':
        assert all(digest(kit/f)==sha for f,sha in pins['files'].items() if f.startswith(('gga/','kaggle_evaluation/')))
    receipt=dict(course=name,machine=platform.machine(),os=platform.system(),kit=pins['commit'],files=len(pins['files']),
                 source=SOURCE,game=ORIGINAL['game_sha256'] if name!='stock' else None,notebooks=IDS,
                 run=os.environ['GITHUB_RUN_ID'],revision=os.environ['GITHUB_SHA'],schedule=schedule)
    (root/'host.json').write_text(json.dumps(receipt,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('course',choices=(*CASES,'stock'))
    args=cli.parse_args()
    play(args.root.resolve(),args.course)

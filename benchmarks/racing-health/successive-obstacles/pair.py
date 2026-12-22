"""Build both contestants and retain the first two organizer runs on a single worker."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
SHARED = HERE.parent/'steering-timeline'
sys.path.insert(1,str(SHARED))
from run import DOWNLOAD, digest, game, prepare, read
from wider import stock

PARENT = DOWNLOAD+'steering-after-a-refill/'
SOURCE = '17c9bcbd221ffb87d8c7c7b96ff0b17bb13ccceca9891fb95e4d8ee71f192a43'
# Layout, minutes and order are frozen in the registration.
PAIRS = {'e':(173205,2,'release'), 'f':(223607,2,'trial'), 'g':(244949,.75,'release'),
         'a':(314159,.5,'trial'), 'stock':(None,.5,'release')}
OTHERS = {'blarglike':'release','cavebots':'trial','asteroid_capitalist':'release'}


def build(root):
    return prepare(root,source_url=PARENT+'practice-source.tar.gz',source_sha=SOURCE,
                   book_url=PARENT+'sdcp-contest.ipynb',study_dir=HERE,patch_file='successive.patch',
                   test_file='test_successive_obstacles.py',test_name='test_successive_obstacles.py',test_counts=(554,558))


def pair(root,name, *, build_sources=build, courses=PAIRS, others=OTHERS, runner=__file__, study=HERE):
    pins=build_sources(root)
    first=courses[name][2] if name in courses else others[name]
    runs=[]
    for role in (first,'release' if first=='trial' else 'trial'):
        start=time.monotonic_ns()
        with (root/(name+'-'+role+'.log')).open('x') as log:
            subprocess.run([sys.executable,runner,root,name,'--role',role],check=True,stdout=log,stderr=subprocess.STDOUT)
        runs.append(dict(role=role,start=start,end=time.monotonic_ns()))
    assert all(digest(root/'kit'/n)==h for n,h in pins['files'].items())
    (root/'host.json').write_text(json.dumps(dict(name=name,system=platform.system(),machine=platform.machine(),
          kit=pins['commit'],files=len(pins['files']),source=SOURCE,builds=read(study/'builds.json'),
          github_run=os.environ.get('GITHUB_RUN_ID'),schedule=runs),indent=2)+'\n')
    # The filename is the camera digest. Store shared pictures once per archive.
    left=root/(name+'-release')/'pictures'
    right=root/(name+'-trial')/'pictures'
    for picture in right.glob('*.jpg'):
        existing=left/picture.name
        if existing.exists() and existing.read_bytes()==picture.read_bytes():
            tmp=picture.with_suffix('.link')
            os.link(existing,tmp)
            tmp.replace(picture)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('name',choices=[*PAIRS,*OTHERS])
    cli.add_argument('--role',choices=['release','trial'])
    a=cli.parse_args()
    root=a.root.resolve()
    if a.role is None:
        pair(root,a.name)
    elif a.name in PAIRS:
        seed,minutes,_=PAIRS[a.name]
        game(root,a.name,a.role,minutes=minutes,seed=seed)
    else:
        stock(root,a.name,a.role)

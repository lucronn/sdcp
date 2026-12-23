"""Compare the conditional debris reader with the selected release in complete Linux games."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parents[1]
sys.path.insert(0, str(HEALTH / 'visible-lookahead'))
from pair import capture, check_player, game, read, role_report, stage

SEEDS = dict(s=410563,t=107043,f=223607,stock=None,w=559310,x=872114,
             e=173205,o=467903,p=479583,q=517157,r=263350,u=446531,v=827579,y=988627,
             z1=912898,z2=614149,z3=473280)
COURSES = {name:(seed,30 if name=='stock' else 120,'trial' if i%2==0 else 'release')
           for i,(name,seed) in enumerate(SEEDS.items())}


def build(root, study=HERE):
    stage(root, notebook_release=read(HERE.parent / 'release.json'))
    (root / 'source').rename(root / 'release')
    (root / 'sdcp-contest.ipynb').rename(root / 'release.ipynb')
    trial = root / 'trial'
    shutil.copytree(root / 'release',trial)
    reserve = HEALTH / 'return-reserve'
    for patch in (reserve/'planner.patch',reserve/'committed-return/other.patch',HERE/'low-health.patch'):
        subprocess.run(['patch','-p1','-i',patch],cwd=trial,check=True)
    subprocess.run([sys.executable,'build_submission.py',root/'trial.ipynb'],cwd=trial,check=True)
    for role,identity in read(study/'builds.json').items():
        check_player(root,role,identity)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('road',choices=COURSES)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--play',choices=('release','trial'))
    mode.add_argument('--audit',choices=('release','trial'))
    a=p.parse_args()
    root=a.root.resolve()
    if a.play:
        seed,seconds,_=COURSES[a.road]
        game(root,a.road,a.play,minutes=seconds/60,seed=seed)
    elif a.audit:
        role_report(root,a.road,a.audit,audit=True,study=HERE,courses=COURSES)
    else:
        capture(root,a.road,study=HERE,courses=COURSES,runner=__file__,audit=True,builder=build)

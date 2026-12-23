"""Play paired released and reachable-refill notebooks from the registered hashes."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'visible-lookahead'))
from pair import capture, check_player, game, read, role_report, stage

COURSES = dict(s=(410563,120,'trial'), e=(173205,120,'release'), f=(223607,120,'trial'),
               o=(467903,120,'release'), p=(479583,120,'trial'), stock=(None,30,'release'),
               t=(107043,120,'trial'), u=(446531,120,'release'), v=(827579,120,'trial'))


def build(root, study=HERE):
    stage(root,notebook_release=read(study/'release.json'))
    (root/'source').rename(root/'release')
    (root/'sdcp-contest.ipynb').rename(root/'release.ipynb')
    shutil.copytree(root/'release',root/'trial')
    subprocess.run(['patch','-p1','-i',study/'planner.patch'],cwd=root/'trial',check=True)
    subprocess.run([sys.executable,'build_submission.py',root/'trial.ipynb'],cwd=root/'trial',check=True)
    ids = read(study/'builds.json')
    for role in ('release','trial'):
        check_player(root,role,ids[role])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('road',choices=COURSES)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--play',choices=('release','trial'))
    mode.add_argument('--audit',choices=('release','trial'))
    args=parser.parse_args()
    root=args.root.resolve()
    if args.play:
        seed,seconds,_=COURSES[args.road]
        game(root,args.road,args.play,minutes=seconds/60,seed=seed)
    elif args.audit:
        role_report(root,args.road,args.audit,audit=True,study=HERE,courses=COURSES)
    else:
        capture(root,args.road,study=HERE,courses=COURSES,runner=__file__,audit=True,builder=build)

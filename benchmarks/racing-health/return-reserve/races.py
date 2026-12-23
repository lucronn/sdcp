"""Run both frozen notebooks on S, T and standard racing."""
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from study import build
from pair import capture, game, role_report

COURSES={'s':(410563,120,'trial'), 't':(107043,120,'release'), 'stock':(None,30,'trial')}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('road',choices=COURSES)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--play',choices=('release','trial'))
    mode.add_argument('--audit',choices=('release','trial'))
    a=parser.parse_args()
    root=a.root.resolve()
    if a.play:
        seed,seconds,_=COURSES[a.road]
        game(root,a.road,a.play,minutes=seconds/60,seed=seed)
    elif a.audit:
        role_report(root,a.road,a.audit,audit=True,study=HERE,courses=COURSES)
    else:
        capture(root,a.road,study=HERE,courses=COURSES,runner=__file__,audit=True,builder=build)

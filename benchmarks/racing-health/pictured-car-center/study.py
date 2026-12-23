"""Play both frozen contestants and preserve any missing decision in the first attempts."""
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'visible-lookahead'))
from pair import capture, game, role_report

COURSES={'f':(223607,120,'trial'), 'e':(173205,120,'release'), 'k':(360555,120,'release'),
         'l':(412311,120,'trial'), 'stock':(None,30,'release'),
         'm':(435889,120,'trial'), 'n':(458258,120,'release')}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('road',choices=COURSES)
    alt=cli.add_mutually_exclusive_group()
    alt.add_argument('--play',choices=('release','trial'))
    alt.add_argument('--audit',choices=('release','trial'))
    args=cli.parse_args()
    root=args.root.resolve()
    if args.play:
        seed,seconds,_=COURSES[args.road]
        game(root,args.road,args.play,minutes=seconds/60,seed=seed)
    elif args.audit:
        role_report(root,args.road,args.audit,audit=True,study=HERE,courses=COURSES)
    else:
        capture(root,args.road,study=HERE,courses=COURSES,runner=__file__,audit=True)

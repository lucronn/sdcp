"""Replay the actual public participant packets with one frozen driver per process."""
import argparse
import json
from pathlib import Path
import sys

from pair import HERE, read
from observe import inspect


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('race','source','kit'):
        cli.add_argument(name,type=Path)
    cli.add_argument('role',choices=('release','trial'))
    cli.add_argument('--other',action='store_true')
    cli.add_argument('--builds',type=Path,default=HERE/'builds.json')
    args=cli.parse_args()
    sys.path[:0]=[str(args.source.resolve()),str(args.kit.resolve())]
    print(json.dumps(inspect(args.race,args.role,args.other,builds=read(args.builds),include_crashes=True),separators=(',',':')))

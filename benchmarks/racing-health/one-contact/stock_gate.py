"""Check the other three stock games against the ordinary organizer and original pictures."""
import argparse
import json
from pathlib import Path
from race_pair import STUDY, OTHERS, read
from score import host_receipt
from stock_outcome import compare


def regressions(root,sources):
    builds=read(STUDY/'builds.json')
    results={}
    for name,first in OTHERS.items():
        folder=root/name
        capture=host_receipt(folder,name,(first,'trial' if first=='release' else 'release'),study=STUDY)
        result=compare(folder,sources,name,builds=builds)
        results[name]=dict(capture=capture,**result)
    return dict(games=results,passed=all(s['passed'] for s in results.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('races','sources','output'):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(regressions(args.races,args.sources),indent=2)+'\n')

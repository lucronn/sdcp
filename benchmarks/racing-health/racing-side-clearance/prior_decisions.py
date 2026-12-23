"""Check the frozen policy on all 46 recorded selected-racer camera and delivered-key histories."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

from courses import HERE
from pair import read, save


def inventory(originals, players, scratch):
    prior=HERE.parent/'next-program-clearance'
    repeats=read(prior/'repeats.json')
    names={name:(group+'-repeat' if name in repeats.get(group,[]) else group)
           for group in ('primary','remaining','unseen') for name in read(prior/(group+'.json'))['roads']}
    assert len(names)==46
    scratch.mkdir()
    def one(item):
        name,group=item
        trace=originals/group/name/(name+'-trial')
        dest=scratch/(name+'.json')
        subprocess.run([sys.executable,HERE/'same_camera.py',trace,players/'trial',players/'kit',dest],check=True)
        result=read(dest)
        frames=[row['frame'] for row in result['differences']]
        return name,dict(controls=result['controls'],changed_frames=frames)
    with ThreadPoolExecutor(3) as workers:
        rows=dict(workers.map(one,names.items()))
    return dict(roads=rows,controls=sum(r['controls'] for r in rows.values()),
                changes=sum(len(r['changed_frames']) for r in rows.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('originals','players','scratch'):cli.add_argument(arg,type=Path)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    out=inventory(args.originals.resolve(),args.players.resolve(),args.scratch.resolve())
    if args.check:assert out==read(HERE/'prior-decisions.json')
    else:save(HERE/'prior-decisions.json',out)

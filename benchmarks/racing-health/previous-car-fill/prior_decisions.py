"""Show how many existing decisions the frozen policy changes on the known camera traces."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
from courses import HERE
from pair import read,save


def inventory(previous, players, output):
    names={n:g for g in ('familiar','unseen')
           for n in read(HERE.parent/'camera-road-horizon'/(g+'.json'))['roads']}
    assert len(names)==30
    output.mkdir(exist_ok=True)
    def one(item):
        name,group=item
        race=previous/group/name/(name+'-trial')
        path=output/(name+'.json')
        subprocess.run([sys.executable,HERE/'same_camera.py',race,players/'trial',players/'kit',path],check=True)
        data=read(path);changes=data['differences']
        return name,dict(controls=data['controls'],changed=len(changes),first=changes[0]['frame'] if changes else None)
    with ThreadPoolExecutor(3) as worker:
        rows=dict(worker.map(one,names.items()))
    return dict(roads=rows,controls=sum(r['controls'] for r in rows.values()),
                changed=sum(r['changed'] for r in rows.values()),roads_changed=sum(bool(r['changed']) for r in rows.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for k in ('previous','players','scratch'):cli.add_argument(k,type=Path)
    cli.add_argument('--check',action='store_true');a=cli.parse_args()
    result=inventory(a.previous.resolve(),a.players.resolve(),a.scratch.resolve())
    if a.check:assert result==read(HERE/'prior-decisions.json')
    else:save(HERE/'prior-decisions.json',result)

"""Compare the revised entrant with every archived reply from the selected racer."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from courses import HEALTH,HERE
from pair import inspect,read,save

PRIOR=HEALTH/'three-racing-crashes/traffic/crossings'


def one(folder, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(folder/'practice.json')['notebook_sha256']==builds['release']['notebook']
    old=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
    result=inspect(folder,'trial',replay_only=True,builds=builds)
    changes=[]
    for turn,choice in zip(old,result['choices'],strict=True):
        assert (turn['frame'],turn['image_sha256'])==(choice['frame'],choice['image'])
        control=[turn['tool'],turn['params']]
        if control!=choice['choice']:
            changes.append(dict(frame=turn['frame'],before=control,after=choice['choice']))
    assert len(changes)+result['matches']==len(old)
    return dict(controls=len(old),matched=result['matches'],changes=changes)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','source','kit'): p.add_argument(key,type=Path)
    p.add_argument('--one',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    root,source,kit=(v.resolve() for v in (a.root,a.source,a.kit))
    if a.one:
        print(json.dumps(one(root,source,kit)))
    else:
        folders=[root/group/n/(n+'-release') for group in ('primary','regression') for n in read(PRIOR/(group+'.json'))['roads']]
        def replay(folder):
            output=subprocess.check_output([sys.executable,__file__,folder,source,kit,'--one'])
            return folder.parent.name,json.loads(output)
        with ThreadPoolExecutor(3) as pool:
            report=dict(pool.map(replay,folders))
        if a.check: assert report==read(HERE/'replay.json')
        else: save(HERE/'replay.json',report)
        print(sum(r['controls'] for r in report.values()),{n:len(r['changes']) for n,r in report.items() if r['changes']})

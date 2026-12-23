"""Compare the frozen general notebook with every decision on each previous road."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from courses import HERE, HEALTH
from pair import inspect, read, save


def compare(folder,source,kit):
    sys.path[:0]=[str(source),str(kit)]
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(folder/'practice.json')['notebook_sha256']==builds['release']['notebook']
    report=inspect(folder,'trial',replay_only=True,builds=builds)
    original=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
    changes=[]
    for turn,choice in zip(original,report['choices'],strict=True):
        assert (turn['frame'],turn['image_sha256'])==(choice['frame'],choice['image'])
        if [turn['tool'],turn['params']]!=choice['choice']:
            changes.append(dict(frame=turn['frame'],original=[turn['tool'],turn['params']],trial=choice['choice']))
    assert len(changes)==len(original)-report['matches']
    return dict(controls=len(original),matched=report['matches'],changes=changes)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','source','kit'):
        p.add_argument(name,type=Path)
    p.add_argument('--single',action='store_true')
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    root,source,kit=(getattr(args,n).resolve() for n in ('root','source','kit'))
    if args.single:
        print(json.dumps(compare(root,source,kit)))
    else:
        study=HEALTH/'road-debris/low-health'
        names=[(g,name) for g in ('primary','regression') for name in read(study/(g+'-archives.json'))]
        def replay(pair):
            group,name=pair
            path=root/group/name/(name+'-trial')
            output=subprocess.check_output([sys.executable,__file__,path,source,kit,'--single'])
            return name,json.loads(output)
        with ThreadPoolExecutor(max_workers=2) as workers:
            result=dict(workers.map(replay,names))
        if args.check:
            assert read(HERE/'archived.json')==result
        else:
            save(HERE/'archived.json',result)
        print({k:len(r['changes']) for k,r in result.items()})

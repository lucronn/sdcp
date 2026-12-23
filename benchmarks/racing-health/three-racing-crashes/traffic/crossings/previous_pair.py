"""Check the revised notebook on both previously completed paired races."""
import argparse
import json
from pathlib import Path
import sys
from hashlib import sha256
from courses import HERE
from pair import inspect,read,save


def compare(source,kit,folders):
    sys.path[:0]=[str(source),str(kit)]
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    results={}
    prior=read(HERE.parent/'builds.json')
    for (road,role),folder in zip((('z3','trial'),('t','release')),folders,strict=True):
        assert read(folder/'practice.json')['notebook_sha256']==prior[role]['notebook']
        report=inspect(folder,'trial',replay_only=True,builds=builds)
        controls=len(report['choices'])
        turns=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
        changes=[]
        for turn,choice in zip(turns,report['choices'],strict=True):
            assert (turn['frame'],turn['image_sha256'])==(choice['frame'],choice['image'])
            prior_choice=[turn['tool'],turn['params']]
            if prior_choice!=choice['choice']:
                changes.append(dict(frame=turn['frame'],original=prior_choice,revised=choice['choice']))
        assert len(changes)==controls-report['matches']
        results[road]=dict(original=role,controls=controls,matched=report['matches'],
                           changes=changes)
    return results


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('source','kit','z3','t'):
        p.add_argument(key,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=compare(a.source.resolve(),a.kit.resolve(),(a.z3.resolve(),a.t.resolve()))
    if a.check:
        assert result==read(HERE/'previous-pair.json')
    else:
        save(HERE/'previous-pair.json',result)
    print(result)

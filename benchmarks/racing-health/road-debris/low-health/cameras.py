"""Replay the conditional notebook on the rescued S life and six earlier complete races."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from courses import HERE, HEALTH, read
from pair import inspect, save


def compare(players, prior, rescued):
    sys.path[:0]=[str(players/'trial'),str(players/'kit')]
    identity=read(HERE/'builds.json')['trial']
    assert sha256((players/'trial/agent.py').read_bytes()).hexdigest()==identity['agent']
    assert sha256((players/'trial.ipynb').read_bytes()).hexdigest()==identity['notebook']
    previous=read(HEALTH/'return-reserve/committed-return/builds.json')['other']
    target=read(HERE.parent/'diagnostics.json')['key376']
    cases=[('rescued-s',rescued,target)]+[(n,prior/n/(n+'-other'),previous) for n in ('s','t','f','stock','w','x')]
    report={}
    for name,race,original in cases:
        receipt=read(race/'practice.json')
        assert (receipt['notebook_sha256'],receipt['source_sha256']) == (original['notebook'],original['agent'])
        rerun=inspect(race,'trial',replay_only=True)
        recorded=list(map(json.loads,(race/'turns.jsonl').read_bytes().splitlines()))
        changed=[]
        for t,r in zip(recorded,rerun['choices'],strict=True):
            assert (r['frame'],r['image'])==(t['frame'],t['image_sha256'])
            old=[t['tool'],t['params']]
            if old!=r['choice']:
                changed.append(dict(frame=t['frame'],image=t['image_sha256'],recorded=old,trial=r['choice']))
        assert rerun['matches']==len(recorded)-len(changed)
        report[name]=dict(controls=len(recorded),matches=rerun['matches'],changed=changed)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('players','prior','rescued'):
        p.add_argument(name,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    table=compare(a.players.resolve(),a.prior.resolve(),a.rescued.resolve())
    if a.check:
        assert read(HERE/'archived.json')==table
    else:
        save(HERE/'archived.json',table)
    print({k:(v['matches'],v['controls']) for k,v in table.items()})

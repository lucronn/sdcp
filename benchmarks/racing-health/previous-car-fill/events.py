"""Locate every changed car reading in a verified live race from its original participant camera."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from courses import HERE
from pair import inspect, read, save


def events(race, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(race/'practice.json')['notebook_sha256']==builds['trial']['notebook']
    recorded = {r['frame']:r for r in map(json.loads,(race/'turns.jsonl').read_bytes().splitlines())}
    current=None
    changes={}
    ignored={}
    play=agent.race_action
    locate=agent.impact_car
    def observe(obs,*args,**kwargs):
        nonlocal current
        current=obs.frame
        return play(obs,*args,**kwargs)
    def measure(colors,near,ordinary,*,previously_full=False):
        revised=locate(colors,near,ordinary,previously_full=previously_full)
        if ordinary is None and previously_full:
            unguarded=locate(colors,near,ordinary)
            if unguarded is not None:
                r=recorded[current]
                ignored[current]=dict(frame=current,image=r['image_sha256'],unguarded_car=list(unguarded),
                                      action=[r['tool'],r['params']])
        if ordinary != revised:
            t=recorded[current]
            value=dict(frame=current,image=t['image_sha256'],old=list(ordinary) if ordinary else None,
                       new=list(revised),search=list(near),score=t['race_score'],action=[t['tool'],t['params']])
            assert current not in changes or changes[current]==value
            changes[current]=value
        return revised
    with patch.object(agent,'race_action',observe),patch.object(agent,'impact_car',measure):
        result=inspect(race,'trial',replay_only=True,builds=builds)
    assert len(result['choices']) == result['matches'] == len(recorded)
    return dict(controls=result['matches'],recovered=sum(r['old'] is None for r in changes.values()),
                corrected=sum(r['old'] is not None for r in changes.values()),events=list(changes.values()),ignored_after_full=list(ignored.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('race','source','kit','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    report=events(a.race.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check:
        assert report==read(a.output)
    else:
        save(a.output,report)

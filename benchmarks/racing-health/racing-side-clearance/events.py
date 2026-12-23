"""Measure which clean side passes triggered another plan on a live participant camera."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch
from courses import HERE
from pair import inspect, read, save


def events(race, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    ids=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==ids['trial']['agent']
    assert read(race/'practice.json')['notebook_sha256']==ids['trial']['notebook']
    check=agent.grazes_track_side
    solver=agent.track_course
    rows={}
    def near(hazards,player,obs,speed,directions):
        result=check(hazards,player,obs,speed,directions)
        if result:
            rows[obs.frame]=dict(frame=obs.frame,picture=sha256(obs.image).hexdigest(),
                                 car=list(player),speed=speed,original=list(directions))
        return result
    def plan(line,hazards,pickups,player,obs,speed,**kw):
        revised=solver(line,hazards,pickups,player,obs,speed,**kw)
        if kw.get('hazard_half_width')==9:
            rows[obs.frame]['revised']=list(revised) or rows[obs.frame]['original']
        return revised
    with patch.object(agent,'grazes_track_side',near), patch.object(agent,'track_course',plan):
        output=inspect(race,'trial',replay_only=True,builds=ids)
    assert len(output['choices'])==output['matches']
    changed=sum(r['original']!=r['revised'] for r in rows.values())
    return dict(controls=output['matches'],replanned=len(rows),changed=changed,events=list(rows.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('race','source','kit','output'):p.add_argument(name,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    measured=events(a.race.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check:assert measured==read(a.output)
    else:save(a.output,measured)

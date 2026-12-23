"""Check native and portable steering on the original camera for each side of the price split."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from triplets import HERE
from pair import inspect,read,save


def examine(races,players,role):
    sys.path[:0]=[str(players/role),str(players/'kit'),str(HERE.parents[1]/'pictured-car-center')]
    import agent
    from score_ink import recorded_plan
    data=read(HERE/'partition.json')
    rows={}
    for road in ('s','t'):
        race=races/road/(road+'-release')
        source={r['frame']:r for r in map(json.loads,(race/'turns.jsonl').read_bytes().splitlines())}
        all_steps=inspect(race,role,True,builds=read(HERE/'builds.json'))['choices']
        choices={r['frame']:r for r in all_steps}
        # First recorded change assigned to each side, plus the registered 11.40 s departure.
        ticks={v[0] for v in data[road]['changed'].values() if v}
        if road=='s':ticks.add(read(HERE.parent/'archived.json')['s']['last_before_departure']['frame'])
        samples=rows[road]={}
        for t in sorted(ticks):
            r=choices[t];tool,params=r['choice']
            state,_=recorded_plan(agent,race,dict(frame=t,image=r['image'],tool=tool,params=params))
            car,obs=state['player'],state['obs']
            cadence=obs.info['grid_frames'];horizontal=agent.pending_track_motion(obs,cadence)
            committed=min(247,max(8,car[0]+horizontal))
            center=agent.scoring_stripe_center(state['line'])
            applies=agent.price_racing_detour(car[0],committed,center)
            normal=agent.track_course(**state)
            with patch.object(agent,'footprint_route',lambda *a,**kw:None):
                numpy=agent.track_course(**state)
                with patch.object(agent,'np',None):
                    scalar=agent.track_course(**state)
            assert normal==numpy==scalar
            args=(state['line'],state['hazards'],state['pickups'],car,cadence,horizontal,state['scroll_speed'])
            kw={k:state[k] for k in ('hit_cost','queued_contact')}
            lateral=agent.track_route(*args,**kw)
            with patch.object(agent,'price_racing_detour',lambda x,after,line:applies):
                flat=agent.track_route(*args,**kw)
            assert lateral==flat
            changed=[source[t]['tool'],source[t]['params']]!=r['choice']
            assert changed==(t in data[road]['changed'][role])
            samples[str(t)]=dict(image=r['image'],car_x=car[0],committed_x=committed,stripe=center,
                                  price_active=applies,changed=changed,native_and_portable=normal,horizontal_only=lateral)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('races',type=Path);p.add_argument('players',type=Path)
    p.add_argument('--role',choices=('returning','other'));p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.role:print(json.dumps(examine(a.races.resolve(),a.players.resolve(),a.role)))
    else:
        rows={r:json.loads(subprocess.check_output([sys.executable,__file__,a.races,a.players,'--role',r])) for r in ('returning','other')}
        if a.check:assert read(HERE/'planners.json')==rows
        else:save(HERE/'planners.json',rows)
        print(sum(len(v) for r in rows.values() for v in r.values()),'camera and policy combinations verified')

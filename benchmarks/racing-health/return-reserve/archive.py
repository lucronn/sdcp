"""Replay both prices on each released camera, then name two earlier S commands for live tests."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from races import HERE
from pair import inspect, read, save
from probe_results import parsed, timeline


def longest_departure(folder, agent):
    from race_score import read_race_score,read_racing_line
    photos=timeline(parsed(folder,'packets.jsonl'))
    runs=[]
    current=None
    started=False
    for tick,key in sorted(photos.items()):
        raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        image=agent.track_image(raw)
        scene,_=read_race_score(image)
        if started and scene=='menu':
            break
        started |= scene=='racing'
        if scene=='racing' and read_racing_line(image)=='purple':
            if current is None or current[-1]+1!=tick:
                current=[]
                runs.append(current)
            current.append(tick)
        else:
            current=None
    span=max(runs,key=len)
    return dict(first=span[0],last=span[-1],ticks=len(span))


def compare(root, players):
    sys.path[:0]=[str(players/'trial'),str(players/'kit')]
    import agent
    ids=read(HERE/'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==ids['trial']['agent']
    result={}
    for road in ('s','t','stock','e','f','o','p','u','v'):
        folder=root/road/(road+'-release')
        assert read(folder/'practice.json')['notebook_sha256']==ids['release']['notebook']
        originals=parsed(folder,'turns.jsonl')
        with patch.object(agent,'racing_detour_ticks',lambda *args:0):
            plain=inspect(folder,'release',True,builds=ids)
        assert plain['matches']==len(originals)
        states={}
        planner=agent.track_course
        def capture(line,hazards,pickups,player,obs,scroll_speed,**options):
            cadence=obs.info['grid_frames']
            states[obs.frame]=dict(player=list(player), start_x=min(247,max(8,player[0]+agent.pending_track_motion(obs,cadence))),
                                   stripe=agent.scoring_stripe_center(line), budget=agent.racing_detour_budget(player[2]))
            return planner(line,hazards,pickups,player,obs,scroll_speed,**options)
        with patch.object(agent,'track_course',capture):
            replay=inspect(folder,'trial',True,builds=ids)
        changes=[]
        for old,new in zip(originals,replay['choices'],strict=True):
            assert new['frame']==old['frame'] and new['image']==old['image_sha256']
            previous=[old['tool'],old['params']]
            if previous!=new['choice']:
                changes.append(dict(frame=new['frame'],image=new['image'],score=old['race_score'],
                                    release=previous,trial=new['choice'],**states[new['frame']]))
        assert len(changes)+replay['matches']==len(originals)
        result[road]=dict(requests=len(originals),release_matches=plain['matches'],changed=len(changes),
                          changed_frames=[r['frame'] for r in changes],first=changes[0] if changes else None)
        if road=='s':
            departure=longest_departure(folder,agent)
            early=[r for r in changes if r['frame']+5<=departure['first']]
            result[road].update(departure=departure,last_before_departure=early[-1] if early else None)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('players',type=Path);p.add_argument('--check',action='store_true')
    a=p.parse_args()
    rows=compare(a.root.resolve(),a.players.resolve())
    dest=HERE/'archived.json'
    if a.check:
        assert rows==read(dest)
    else:save(dest,rows)
    for name,row in rows.items():
        print(name,row['requests'],row['changed'],row['first'] and row['first']['frame'],flush=True)

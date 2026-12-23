"""Measure the two observed four-tick programs against the visible road at the disputed picture."""
import argparse
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from exchange import HERE, ROADS, read, save
from choices import parsed
from race_packets import CATALOG, restore


def positions(x, y, keys, step):
    for held in keys:
        x = min(247,max(8,x+step*(('ArrowRight' in held)-('ArrowLeft' in held))))
        y = min(249,max(8,y+step*(('ArrowDown' in held)-('ArrowUp' in held))))
        yield x,y


def measure(originals, players, road):
    sys.path[:0] = [str(players/'trial'), str(players/'kit')]
    import agent
    folder = originals/ROADS[road][0]/road/(road+'-trial')
    target = read(HERE/'choices.json')[road]
    tick = target['frame']
    @lru_cache(maxsize=40)
    def jpeg(key):
        data = (folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==key
        return data
    catalog = None
    driver = agent.Agent()
    plan = agent.track_course
    result = {}
    def inspect(line,hazards,pickups,car,obs,speed,**kwargs):
        directions = plan(line,hazards,pickups,car,obs,speed,**kwargs)
        if obs.frame!=tick:
            return directions
        grid = obs.info['grid_frames']
        pending = [next((s['keys'] for s in obs.program if s['start_frame']<=t<s['end_frame']),[])
                   for t in range(tick,tick+grid)]
        x,y = list(positions(*car[:2],pending,agent.TRACK_SPEED))[-1]
        result.update(frame=tick,image=target['picture'],car=list(car),scroll_speed=speed,
                      committed_keys=pending,at_delivery=[x,y],programs={})
        for role in ('release','trial'):
            points=list(positions(x,y,target[role]['keys'],agent.TRACK_SPEED))
            hits=[]
            for offset,(px,py) in enumerate(points,1):
                row=py-round((grid+offset)*speed)
                hits.append(hazards.crop((px-8,row-8,px+9,row+9)).histogram()[255])
            result['programs'][role]=dict(centers=[list(p) for p in points],overlap_pixels=hits)
        return directions
    with patch.object(agent,'track_course',inspect):
        for packet,turn in zip(parsed(folder,'packets.jsonl'),parsed(folder,'turns.jsonl'),strict=True):
            catalog=packet.get(CATALOG,catalog)
            obs=SimpleNamespace(**restore(packet,catalog,jpeg))
            answer=driver.step(obs,catalog)
            assert [answer.tool,answer.params]==[turn['tool'],turn['params']]
            if obs.frame==tick:
                assert turn['image_sha256']==target['picture'] and result
                return result
    raise ValueError('Missing target frame')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('originals',type=Path)
    p.add_argument('players',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    rows={road:measure(args.originals.resolve(),args.players.resolve(),road) for road in ROADS}
    if args.check: assert rows==read(HERE/'pictured-paths.json')
    else:save(HERE/'pictured-paths.json',rows)

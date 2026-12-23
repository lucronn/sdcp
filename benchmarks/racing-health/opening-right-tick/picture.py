"""Measure three possible paths against the road visible before the opening turn."""
import argparse
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from race import HERE, read, save
from register import parsed
from race_packets import CATALOG, restore


def positions(x, y, keys, step):
    for held in keys:
        x = min(247,max(8,x+step*(('ArrowRight' in held)-('ArrowLeft' in held))))
        y = min(249,max(8,y+step*(('ArrowDown' in held)-('ArrowUp' in held))))
        yield x,y


def measure(folder, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    target = read(HERE/'choice.json')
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
        result.update(frame=tick,image=target['image'],car=list(car),scroll_speed=speed,
                      committed_keys=pending,at_delivery=[x,y],programs={})
        for role, keys in {'control':target['original'], **target['alternatives']}.items():
            points=list(positions(x,y,keys,agent.TRACK_SPEED))
            hits=[]
            wider=[]
            for offset,(px,py) in enumerate(points,1):
                row=py-round((grid+offset)*speed)
                hits.append(hazards.crop((px-8,row-8,px+9,row+9)).histogram()[255])
                wider.append(hazards.crop((px-9,row-8,px+10,row+9)).histogram()[255])
            result['programs'][role]=dict(centers=[list(p) for p in points],overlap_pixels=hits,with_side_pixel=wider)
        return directions
    with patch.object(agent,'track_course',inspect):
        for packet,turn in zip(parsed(folder,'packets.jsonl'),parsed(folder,'turns.jsonl'),strict=True):
            catalog=packet.get(CATALOG,catalog)
            obs=SimpleNamespace(**restore(packet,catalog,jpeg))
            answer=driver.step(obs,catalog)
            assert [answer.tool,answer.params]==[turn['tool'],turn['params']]
            if obs.frame==tick:
                assert turn['image_sha256']==target['image'] and result
                native={round(t*20):key for p in parsed(folder,'packets.jsonl') for t,key in p['frames']}
                readings={}
                for f in range(tick+4,tick+13):
                    key=native[f]
                    colors=agent.race_colors(agent.track_image(jpeg(key)))
                    car=agent.track_player(colors.car,colors.filled)
                    readings[str(f)]=dict(image=key,ordinary_car=list(car) if car else None)
                result['subsequent_camera']=readings
                return result
    raise ValueError('Missing target frame')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('original','source','kit'):
        p.add_argument(name,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    data=measure(a.original.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check:
        assert data==read(HERE/'pictured-paths.json')
    else:
        save(HERE/'pictured-paths.json',data)

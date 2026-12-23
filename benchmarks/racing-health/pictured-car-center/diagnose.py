"""Repeat the first steering difference and exchange individual readings from the two cameras."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import ImageChops

HERE = Path(__file__).resolve().parent
SAMPLE = HERE.parent/'visible-lookahead/first-different-turn'
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from race_packets import CATALOG, restore


def diagnose(race, source, kit):
    sys.path[:0] = [str(source),str(kit)]
    import agent
    from agent import Agent, track_course
    target = json.loads((SAMPLE/'comparison.json').read_bytes())['release']['frame']

    @lru_cache(maxsize=128)
    def picture(path):
        data=path.read_bytes()
        assert sha256(data).hexdigest()==path.stem
        return data

    prefix=[]
    catalog=None
    for record in map(json.loads,(race/'packets.jsonl').read_bytes().splitlines()):
        catalog=record.get(CATALOG,catalog)
        packet=restore(record,catalog,lambda key:picture(race/'pictures'/(key+'.jpg')))
        if packet['frame']==target:
            break
        prefix.append(packet)
    assert len(prefix)==62 and packet['frame']==252
    mac=restore(json.loads((SAMPLE/'mac-packet.json').read_bytes()),catalog,lambda key:picture(SAMPLE/(key+'.jpg')))
    cameras={'mac':mac,'linux':packet}
    evidence={}
    features={}
    for host,obs in cameras.items():
        participant=Agent()
        for prior in prefix:
            participant.step(SimpleNamespace(**prior),catalog)
        def watch(line,hazards,pickups,player,turn,speed,**prices):
            features[host] = dict(line=line,hazards=hazards,pickups=pickups,player=player,obs=turn,scroll_speed=speed,**prices)
            return track_course(**features[host])
        with patch.object(agent,'track_course',watch):
            action=participant.step(SimpleNamespace(**obs),catalog)
        raw=agent.race_colors(agent.track_image(obs['image'])).car
        car=features[host]['player']
        # Take the ordinary majority over all 16 columns at the pictured square, independently of the trial's central five.
        band=[y for y in range(150,195) if sum(raw.crop((120,y,136,y+1)).tobytes())>=8*255]
        assert band==list(range(164,180))
        evidence[host]=dict(player=car,visible_top=band[0],visible_bottom=band[-1],keys=action.params,
                            speed=features[host]['scroll_speed'])
    swapped={}
    for host,other in [('mac','linux'),('linux','mac')]:
        baseline,alternative=features[host],features[other]
        probes={}
        for key in ('line','hazards','pickups','scroll_speed','hit_cost','queued_contact'):
            probes[key]=list(track_course(**{**baseline,key:alternative[key]}))
        for i,key in enumerate(('x','y','health')):
            car=list(baseline['player'])
            car[i]=alternative['player'][i]
            probes[key]=list(track_course(**{**baseline,'player':car}))
        swapped[host]=dict(original=list(track_course(**baseline)),single_exchange=probes)
    inks=[agent.race_colors(agent.track_image(obs['image'])).car for obs in cameras.values()]
    changes=ImageChops.difference(*inks).crop((120,164,136,180))
    missing=[(x+120,y+164) for y in range(16) for x in range(16) if changes.getpixel((x,y))]
    return dict(agent=sha256((source/'agent.py').read_bytes()).hexdigest(),frame=target,observations=evidence,
                differing_car_pixels=missing,plans=swapped)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('prior_linux_race','source','kit'):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(json.dumps(diagnose(a.prior_linux_race.resolve(),a.source.resolve(),a.kit.resolve()),indent=2))

"""Replay the recorded public packets and read the stripe and score from the pictures."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from types import SimpleNamespace

import polars as pl

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from race_packets import CATALOG, restore


def read(path):
    return json.loads(path.read_bytes())


def inspect(race, role, replay_only=False, *, builds=None, include_crashes=False):
    from agent import Agent, race_colors, track_image, track_player
    from race_score import read_race_score, read_racing_line, summarize_races

    receipt=read(race/'practice.json')
    official,=read(race/'gga_run_details.json')['per_game_results']
    saved,=pl.read_parquet(race/'submission.parquet').to_dicts()
    assert saved==receipt['gateway_row'] and official['score']==receipt['raw_score'] and official['seed']==receipt['seed']
    rows=[json.loads(t) for t in (race/'turns.jsonl').read_bytes().splitlines()]
    packets=[json.loads(t) for t in (race/'packets.jsonl').read_bytes().splitlines()]
    if not replay_only:
        ids=read(HERE/'builds.json') if builds is None else builds
        assert receipt['notebook_sha256']==ids[role]['notebook'] and receipt['source_sha256']==ids[role]['agent']

    @lru_cache(maxsize=64)
    def jpeg(key):
        data=(race/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==key
        return data

    @lru_cache(maxsize=64)
    def reading(key):
        board=track_image(jpeg(key))
        scene,points=read_race_score(board)
        stripe=read_racing_line(board) if scene=='racing' else None
        return scene,points,stripe

    policy=Agent()
    catalog=None
    camera={}
    choices=[]
    elapsed=[]
    matches=0
    for packet,turn in zip(packets,rows,strict=True):
        catalog=packet.get(CATALOG,catalog)
        obs=SimpleNamespace(**restore(packet,catalog,jpeg))
        assert (obs.frame,packet['image'])==(turn['frame'],turn['image_sha256'])
        action=policy.step(obs,catalog)
        choice=[action.tool,action.params]
        matched=choice==[turn['tool'],turn['params']]
        matches+=matched
        choices.append(dict(frame=obs.frame,choice=choice,image=packet['image'],until=getattr(policy.race_scroll,'return_until',None)))
        for seconds,key in (*packet.get('history',[]),*packet['frames']):
            frame=round(seconds*obs.info['fps'])
            assert frame not in camera or camera[frame]==key
            camera[frame]=key
        if not replay_only:
            assert reading(packet['image'])==(turn['race_screen'],turn['race_score'],turn['race_line'])
            if obs.last_action:
                elapsed.append(obs.last_action.get('ok') and not obs.last_action.get('dropped'))
    if replay_only:
        return dict(matches=matches,choices=choices)
    frames={tick:reading(key) for tick,key in sorted(camera.items())}
    counter=Counter('menu' if scene=='menu' else (line or 'unknown') for scene,_,line in frames.values())
    first,last=rows[0],rows[-1]
    n=round(receipt['minutes']*60*first['fps'])
    expected=list(range(first['grid_frames'],n,first['grid_frames']))
    complete=(all(elapsed) and [t['frame'] for t in rows]==expected and sorted(camera)==list(range(1,expected[-1]+1))
              and official['status']=='ok' and official['elapsed_s']==60*receipt['minutes'] and official['picture_stats']['drawn']==n
              and len(elapsed)==len(expected)-1 and official['steps']==len(expected)
              and official['cadence_stats']['replies']==len(expected) and not any((receipt['agent_errors'],receipt['wall_capped_s'],
                 official['action_errors'],official['dropped'],official['cadence_stats']['refused'],official['render_stats']['input_timeouts'])))
    final_key=last['image_sha256']
    # The recorder saves the last readable racing HUD, even if subsequent pictures arrive.
    samples=[(row['frame'], *frames[row['frame']][:2]) for row in rows]
    rebuilt=summarize_races(samples)
    assert all(rebuilt[key]==value for key,value in receipt['racing'].items())
    hud=next((row for row in reversed(rows) if row['race_screen']=='racing' and row['race_score'] is not None),None)
    if hud is None:
        assert not (race/'last-hud.jpg').exists() and not (race/'last-hud.json').exists()
    else:
        assert digest_file(race/'last-hud.jpg')==hud['image_sha256']
        assert read(race/'last-hud.json')==dict(frame=hud['frame'],seconds=hud['seconds'],score=hud['race_score'])
    window={str(t):dict(score=frames[t][1],stripe=frames[t][2],image=camera[t]) for t in range(340,377) if t in camera}
    if race.name.startswith('a-'):
        for row in window.values():
            board=track_image(jpeg(row['image']))
            colors=race_colors(board)
            car=track_player(colors.car,colors.filled)
            if car is not None:
                x,y,_=car
                # Read the median height of the five central columns of the 16-row sprite.
                row['filled_rows']=int(median(sum(bool(colors.filled.getpixel((cx,cy)))
                                                  for cy in range(y-8,y+8)) for cx in range(x-2,x+3)))
    report=dict(complete=complete,turns=len(rows),drawn=official['picture_stats']['drawn'],native_frames=len(camera),
                counts=dict(counter),final=frames[last['frame']][1],
                final_image=final_key,game_overs=len(receipt['racing']['completed_scores']),gateway_seed=receipt['seed'],
                course=(receipt.get('practice_racing_layout') or {}).get('seed','stock'),raw=official['score'],saved=saved['score'],
                matched=matches,choices=choices,window=window)
    if include_crashes:
        crashes=[]
        previous='menu'
        for tick,(scene,_,_) in frames.items():
            if (previous,scene)==('racing','menu'):
                crashes.append(dict(frame=tick,image=camera[tick]))
            previous=scene
        report['native_crashes']=crashes
    return report


def digest_file(path):
    return sha256(path.read_bytes()).hexdigest()


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for arg in ('race','source','kit'):
        p.add_argument(arg,type=Path)
    p.add_argument('role',choices=('release','trial'))
    p.add_argument('--on-other',action='store_true')
    a=p.parse_args()
    sys.path[:0]=[str(a.source.resolve()),str(a.kit.resolve())]
    print(json.dumps(inspect(a.race,a.role,a.on_other),separators=(',',':')))

"""Measure the first real steering and picture differences and the target crash window."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from study import COURSES,HERE,read
from probe_results import parsed,timeline


def difference(first,second):
    ticks=sorted(first.keys()|second.keys())
    for i,t in enumerate(ticks):
        a,b=first.get(t),second.get(t)
        if a!=b:
            return dict(matched=i,frame=t,release=a,trial=b)
    return dict(matched=len(ticks),frame=None)


def examine(root,players,mac):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    from agent import track_image, track_player, race_colors
    from race_score import read_race_score, read_racing_line
    result={}
    for name in (('s',) if mac else COURSES):
        folder=root if mac else root/name
        frames={}; choices={};images={}
        window={}
        for role in ('release','trial'):
            race=folder/(name+'-'+role)
            turns=parsed(race,'turns.jsonl')
            choices[role]={r['frame']:[r['tool'],r['params']] for r in turns}
            images[role]={r['frame']:r['image_sha256'] for r in turns}
            frames[role]=timeline(parsed(race,'packets.jsonl'))
            if name=='s':
                window[role]={}
                for tick in (124,276,280,284,288,292,293,295,296,358,396):
                    key=frames[role].get(tick)
                    if key is None:
                        continue
                    raw=(race/'pictures'/(key+'.jpg')).read_bytes()
                    assert sha256(raw).hexdigest()==key
                    board=track_image(raw)
                    scene,score=read_race_score(board)
                    car=None;stripe=None
                    if scene=='racing':
                        c=race_colors(board)
                        car=track_player(c.car,c.filled);stripe=read_racing_line(board)
                    window[role][str(tick)]=dict(image=key,score=score,scene=scene,car=list(car) if car else None,stripe=stripe)
        control=difference(choices['release'],choices['trial'])
        tick=control['frame']
        if tick is not None:
            control['both_pictures']={role:images[role].get(tick) for role in ('release','trial')}
        row=dict(first_control=control,first_picture=difference(frames['release'],frames['trial']))
        if window: row['s_window']=window
        result[name]=row
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path);cli.add_argument('players',type=Path)
    cli.add_argument('--mac',action='store_true');cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=examine(a.root.resolve(),a.players.resolve(),a.mac)
    dest=HERE/('mac-paths.json' if a.mac else 'paths.json')
    if a.check:assert result==read(dest)
    else:dest.write_text(json.dumps(result,indent=2)+'\n')

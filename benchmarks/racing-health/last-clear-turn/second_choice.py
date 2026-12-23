"""Check whether the real square next to the orange obstacles changed the next four controls."""
import argparse
import json
from pathlib import Path
import sys
from PIL import Image
from study import HERE,read
from second_refill import SAMPLES
from probe_results import parsed
sys.path.insert(0,str(HERE.parent/'pictured-car-center'))
from score_ink import recorded_plan


def examine(race,players):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    import agent
    turns={r['frame']:r for r in parsed(race,'turns.jsonl')}
    output=[]
    for tick,(key,box) in SAMPLES.items():
        r=turns[tick]
        assert r['image_sha256']==key
        values,_=recorded_plan(agent,race,dict(frame=tick,image=key,tool=r['tool'],params=r['params']))
        raw=values['pickups']
        assert box in agent.component_boxes(raw)
        without=raw.copy();without.paste(0,box)
        only=Image.new('L',raw.size);only.paste(raw.crop(box),box[:2])
        def route(field):
            return agent.track_course(**{**values,'pickups':field})
        output.append(dict(frame=tick,image=key,box=list(box),car=list(values['player']),original=route(raw),
                           without=route(without),only=route(only)))
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('race',type=Path);p.add_argument('players',type=Path);p.add_argument('--check',action='store_true')
    a=p.parse_args()
    data=examine(a.race.resolve(),a.players.resolve())
    dest=HERE/'second-choice.json'
    if a.check:assert read(dest)==data
    else:dest.write_text(json.dumps(data,indent=2)+'\n')

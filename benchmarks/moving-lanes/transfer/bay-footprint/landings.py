"""Locate final hops and measure each sprite against the opening in original JPEG coordinates."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'decision-clock'))
from measure import bay_bounds, records
from transfer_score import decode, marks


def landings(root):
    frames, controls, _=records(root)
    def load(tick):
        data=(root/'pictures'/(frames[tick]+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==frames[tick]
        return data
    bounds=bay_bounds(load(min(frames)))
    def occupants(tick):
        mask,_=decode(load(tick))
        return {i for x,y,_ in marks(mask) if abs(y-34)<=6
                for i,(a,b) in enumerate(bounds,1) if a<=x<b}
    found=[]
    for f, (action, params) in controls.items():
        if action!='press_key' or params.get('key')!='ArrowUp' or any(f+i not in frames for i in (7,8,9)):
            continue
        mask,over=decode(load(f))
        last_log=[x for x,y,_ in marks(mask) if abs(y-85)<=6]
        if over or len(last_log)!=1:
            continue
        prior=occupants(f)
        with Image.open(BytesIO(load(f+7))) as im:
            # At 350 ms the airborne sprite is over the doorway. Limit the horizontal
            # window to the moving frog's position so parked pieces are excluded.
            x=last_log[0]
            box=(max(0,x-45),20,min(im.width,x+46),54)
            r,g,b=np.asarray(im.crop(box).convert('RGB')).transpose(2,0,1)
        y,x=np.nonzero((r<65)&(g>142)&(b<70))
        if len(x)<100:
            continue
        left=int(x.min())+box[0]
        right=int(x.max())+box[0]+1
        center=float(np.mean(x))+box[0]
        selected=[i for i,(a,b) in enumerate(bounds,1) if a<=center<b and i not in prior]
        if len(selected)!=1:
            continue
        bay=selected[0]
        a,b=bounds[bay-1]
        after=occupants(f+8)
        confirmed=after==occupants(f+9)
        found.append(dict(decision_frame=f,seconds=f/20,decision_jpeg=frames[f],airborne_frame=f+7,
                          airborne_jpeg=frames[f+7],next_two=[frames[f+8],frames[f+9]],bay=bay,
                          bay_edges=[a,b],green_sprite_edges=[left,right],green_pixel_center=round(center,2),
                          margin_px=min(left-a,b-right),prior_bays=sorted(prior),
                          landed_in_bay=confirmed and bay in after,bays_after=sorted(after),
                          consecutive_confirmation=confirmed))
    return found


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('game',type=Path)
    args=cli.parse_args()
    print(json.dumps(landings(args.game),indent=2))

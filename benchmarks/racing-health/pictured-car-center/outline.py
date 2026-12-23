"""Read the square's outer edges from the original 640-pixel JPEG to check both 256-pixel car readers."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent


def measured_center(strips, widths):
    # Each of the eleven parallel scan lines must retain real background on both sides.
    edges=Counter()
    for strip in strips:
        hits=np.flatnonzero(strip)
        if len(hits)<26 or hits[0]==0 or hits[-1]==len(strip)-1:
            continue
        width=int(hits[-1]-hits[0]+1)
        if width in widths:
            edges[int(hits[0])+width//2]+=1
    if not edges:
        return None
    center, votes=edges.most_common(1)[0]
    return center if votes>=8 else None


def native_center(raw, approx):
    with Image.open(BytesIO(raw)) as im:
        if im.size!=(640,640):
            return None
        # The public organizer's visible square is centered in a 640px camera with 64px margins.
        # Restrict labels to whole, 32px squares with confirmed exterior edges on both axes.
        cx,cy=(64+2*c for c in approx)
        left,top=cx-22,cy-22
        if min(left,top)<64 or cx+23>576 or cy+23>576:
            return None
        rgb=np.asarray(im.crop((left,top,cx+23,cy+23)).convert('RGB'),dtype=np.int16)
    r,g,b=rgb.transpose(2,0,1)
    painted=((np.maximum.reduce([r,g,b])<100) | (b-r>55) | ((b-g>55)&(r-g>20)))
    row=measured_center(painted[:,12:33:2].T,(32,))
    horizontal=painted[12:33:2,:]
    strict_x=measured_center(horizontal,(32,))
    # Chroma resampling can paint one extra source pixel on each side of the car.
    # Check the same center across eight cuts. Vertical labels still require exactly 32 native rows.
    col=measured_center(horizontal,(30,32,34))
    if row is None or col is None:
        return None
    native_y=top+row-64
    native_x=left+col-64
    if native_y%2 or native_x%2:
        return None
    return native_x//2,native_y//2,strict_x==col


def audit(archive,release,trial):
    builds=json.loads((HERE/'builds.json').read_bytes())
    assert sha256((release/'agent.py').read_bytes()).hexdigest()==builds['release']['agent']
    assert sha256((trial/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    sys.path.insert(0,str(release))
    import agent
    spec=importlib.util.spec_from_file_location('calibrated_car',trial/'agent.py')
    new=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=new
    spec.loader.exec_module(new)
    paths={}
    observed=0
    for race in sorted(archive.glob('*/*-release'))+sorted(archive.glob('*/*-trial')):
        for b in (race/'turns.jsonl').read_bytes().splitlines():
            turn=json.loads(b)
            if turn['race_screen']!='racing':
                continue
            observed+=1
            key=turn['image_sha256']
            paths[key]=race/'pictures'/(key+'.jpg')
    counts=Counter()
    errors=[Counter(),Counter()]
    strict_errors=[Counter(),Counter()]
    for key,path in paths.items():
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==key
        board=agent.track_image(raw)
        if board is None:
            continue
        c=agent.race_colors(board)
        old=agent.track_player(c.car,c.filled)
        current=new.track_player(c.car,c.filled)
        if old is None or current is None:
            continue
        counts['detected']+=1
        label=native_center(raw,old[:2])
        if label is None:
            continue
        counts['labeled']+=1
        for count,coords in zip(errors,(old,current)):
            count[abs(coords[1]-label[1])]+=1
        if label[2]:
            for count,coords in zip(strict_errors,(old,current)):
                count[abs(coords[1]-label[1])]+=1
        counts['improved']+=abs(current[1]-label[1])<abs(old[1]-label[1])
        counts['worse']+=abs(current[1]-label[1])>abs(old[1]-label[1])
    return dict(racing_observations=observed,unique_jpegs=len(paths),**counts,
                exact_width_and_height=dict(release=dict(sorted(strict_errors[0].items())),trial=dict(sorted(strict_errors[1].items()))),
                absolute_row_error=dict(release=dict(sorted(errors[0].items())),trial=dict(sorted(errors[1].items()))))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','release','trial'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.archive,a.release,a.trial),indent=2))

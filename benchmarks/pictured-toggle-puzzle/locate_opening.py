"""Choose a bounded playfield from the separately recorded opening and record its location."""
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from tile_toggle import _read_layout

photo, destination = map(Path, sys.argv[1:])
image=Image.open(photo)
layout=_read_layout(np.asarray(image.convert("L"),dtype=np.int16))
if layout is None:
    raise SystemExit(2)
xs,ys,_,_ = layout
if max(xs[-1]-xs[0],ys[-1]-ys[0])>240:
    raise ValueError("The pictured grid exceeds this crop")
left,top=round((xs[0]+xs[-1])/2)-124,round((ys[0]+ys[-1])/2)-124
status=[xs[0]-24,ys[-1]+19,min(250,xs[-1]-xs[0]+48),39]
box=[left,top,248,248]
data=dict(board=box,status=status,columns=len(xs)-1,rows=len(ys)-1)
destination.write_text(json.dumps(data,indent=2)+"\n")
print(json.dumps(data))

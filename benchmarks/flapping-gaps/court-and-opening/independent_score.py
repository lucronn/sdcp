"""Read the independent game's printed HUD using four hand-labelled pilot pictures."""
from io import BytesIO
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image

ANCHORS={0:40,1:320,2:440,3:580}


def ink(raw):
    with Image.open(BytesIO(raw)) as im:
        w,h=im.size
        glyph=np.asarray(im.crop((w//2-23,h//2-248,w//2+28,h//2-192)).convert("RGB"))
    return np.stack((glyph.max(axis=2)<62,glyph.min(axis=2)>221))


def reference(pilot):
    steps={r["frame"]:r["image"] for r in json.loads((pilot/"pictures.json").read_bytes())}
    return {n:ink((pilot/"pictures"/(steps[f]+".jpg")).read_bytes()) for n,f in ANCHORS.items()}


def read_score(folder,templates):
    packets=json.loads((folder/"pictures.json").read_bytes())
    frames={round(t*20):key for p in packets for t,key in p["recent"]}
    relevant=np.logical_or.reduce(list(templates.values()))
    cache={}
    changes=[]
    unknown=0
    for tick,key in sorted(frames.items()):
        if key not in cache:
            raw=(folder/"pictures"/(key+".jpg")).read_bytes()
            if sha256(raw).hexdigest()!=key:
                raise ValueError("Camera digest mismatch")
            seen=ink(raw)
            fits=sorted((float((seen[relevant]!=ref[relevant]).mean()),n) for n,ref in templates.items())
            cache[key]=fits[0][1] if fits[0][0]<.16 and fits[1][0]-fits[0][0]>.05 else None
        value=cache[key]
        if value is None:
            unknown+=1
        elif not changes or changes[-1]["score"]!=value:
            changes.append({"frame":tick,"seconds":tick/20,"score":value,"jpeg":key})
    return {"peak":max((c["score"] for c in changes),default=None),"changes":changes,
            "unreadable":unknown,"camera_frames":len(frames)}

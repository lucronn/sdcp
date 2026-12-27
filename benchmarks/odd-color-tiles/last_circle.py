"""Measure the contrast and repeatability of the last recorded circle board."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from circle_evidence import read


def contrast(folder):
    turns=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    key=turns[-1]["image_sha256"]
    content=(folder/"pictures"/(key+".jpg")).read_bytes()
    assert sha256(content).hexdigest()==key
    image=Image.open(BytesIO(content)).convert("RGB")
    board=read(image)
    if board is None:
        return {"recognized_geometry":False,"image":key}
    rgb=np.asarray(image,dtype=int)
    values=[]
    for cx,cy,rx,ry in board.circles:
        dx,dy=round(rx/4),round(ry/4)
        samples=[rgb[y-3:y+4,x-3:x+4] for x,y in ((cx,cy),(cx-dx,cy),(cx+dx,cy),(cx,cy-dy),(cx,cy+dy))]
        medians=[np.median(a,axis=(0,1)).astype(int) for a in samples]
        values.append({"center":[cx,cy],"sample_medians":[m.tolist() for m in medians],
                      "largest_within_patch_range":int(max(np.ptp(a,axis=(0,1)).max() for a in samples))})
    centers=np.array([v["sample_medians"][0] for v in values])
    center_differences=np.max(abs(centers-np.median(centers,axis=0)),axis=1)
    last=max((r for r in turns if r["tool"]=="click"),key=lambda r:r["frame"],default=None)
    first=len(turns)-1
    while first and turns[first-1]["image_sha256"]==key:
        first-=1
    return {"recognized_geometry":True,"image":key,"last_visible_s":turns[-1]["seconds"],
            "identical_decision_pictures_at_end":len(turns)-first,"first_of_identical_s":turns[first]["seconds"],
            "last_click_s":None if last is None else last["seconds"],"hearts":board.hearts,"pieces":values,
            "largest_channel_difference":int(center_differences.max())}


if __name__=="__main__":
    print(json.dumps(contrast(Path(sys.argv[1])),indent=2))

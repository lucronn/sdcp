"""Check contacts with the round pieces against original images and the displayed level."""
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image


def groups(bits,minimum):
    ends=np.flatnonzero(np.diff(np.r_[False,bits,False])).reshape(-1,2)
    return [(int(l),int(r)) for l,r in ends if r-l>=minimum]


@dataclass
class Board:
    circles: list
    colors: np.ndarray
    target: int | None
    hearts: int
    level: np.ndarray


def read(image):
    rgb=np.asarray(image,dtype=int)
    h,w=rgb.shape[:2]
    # The white page margin begins below the blue bar containing the level and hearts.
    white=rgb.min(axis=2)>245
    inside=white[:,w//50] & white[:,w-1-w//50]
    rows=groups(inside,h//3)
    if len(rows)!=1:
        return None
    y0,y1=rows[0]
    if not h*.03<y0<h*.25:
        return None
    ink=(255-rgb[y0:y1].min(axis=2))>14
    xs=groups(ink.sum(axis=0)>max(6,.10*ink.sum(axis=0).max()),15)
    ys=groups(ink.sum(axis=1)>max(6,.10*ink.sum(axis=1).max()),15)
    if not (2<=len(xs)<=8 and 2<=len(ys)<=8):
        return None
    circles,colors=[],[]
    for t,b in ys:
        for l,r in xs:
            cx,cy=(l+r)//2,(t+b)//2
            cut=ink[t:b,l:r]
            if not (.86<(r-l)/(b-t)<1.15 and .65<cut.mean()<.88):
                return None
            if not all(cut[int(y*(b-t)),int(x*(r-l))]==expected for x,y,expected in
                       ((.5,.5,True),(.5,.23,True),(.77,.5,True),(.06,.06,False),(.94,.94,False))):
                return None
            patch=rgb[y0+cy-3:y0+cy+4,cx-3:cx+4]
            if np.max(np.ptp(patch,axis=(0,1)))>5:
                return None
            colors.append(np.median(patch,axis=(0,1)).astype(int))
            circles.append((cx,y0+cy,(r-l)/2,(b-t)/2))
    colors=np.array(colors)
    common=np.median(colors,axis=0)
    distances=np.max(abs(colors-common),axis=1)
    sorted_dist=sorted(distances)
    target=(int(np.argmax(distances)) if sorted_dist[-2]<=3 and sorted_dist[-1]>=max(4,3*sorted_dist[-2]) else None)
    header=rgb[:y0]
    red=(header[:,:,0]>150)&(header[:,:,1]<80)&(header[:,:,2]<80)
    hearts=groups(red.sum(axis=0)>2,6)
    if not 1<=len(hearts)<=3:
        return None
    text=(header.min(axis=2)>160)&(np.ptp(header,axis=2)<45)
    level=text[:,int(w*.65):hearts[0][0]-5]
    return Board(circles,colors,target,len(hearts),level)


def measure(folder):
    rows=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    @lru_cache(maxsize=12)
    def board(i):
        key=rows[i]["image_sha256"]
        data=(folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==key
        return read(Image.open(BytesIO(data)).convert("RGB"))
    clicks=[i for i,row in enumerate(rows) if row["tool"]=="click"]
    records=[]
    for order,i in enumerate(clicks):
        row=rows[i]
        pre=board(i)
        evidence={"seconds":row["seconds"],"frame":row["frame"],"click":row["params"],"pre_image":row["image_sha256"]}
        label="unresolved target"
        if i+1==len(rows) or not rows[i+1]["previous"].get("ok"):
            label="unconfirmed input"
        elif pre is not None and pre.target is not None:
            x,y=row["params"]["x"],row["params"]["y"]
            cx,cy,rx,ry=pre.circles[pre.target]
            evidence.update(target_center=[cx,cy],radii=[rx,ry],ordinary_rgb=np.median(pre.colors,axis=0).astype(int).tolist(),
                            target_rgb=pre.colors[pre.target].tolist(),hearts=pre.hearts)
            if ((x-cx)/rx)**2+((y-cy)/ry)**2 >= 1:
                label="incorrect contact"
            else:
                label="target contact, progression unresolved"
                limit=clicks[order+1] if order+1<len(clicks) else len(rows)-1
                for j in range(i+1,min(i+9,limit+1)):
                    post=board(j)
                    if post is None or post.hearts!=pre.hearts or post.level.shape!=pre.level.shape:
                        continue
                    changed=int(np.count_nonzero(post.level!=pre.level))
                    if changed>=6 and (pre.target!=post.target or pre.colors.shape!=post.colors.shape
                                       or np.max(abs(pre.colors-post.colors))>6):
                        label="confirmed new level"
                        evidence.update(post_frame=rows[j]["frame"],post_image=rows[j]["image_sha256"],
                                        changed_level_pixels=changed)
                        break
        evidence["outcome"]=label
        records.append(evidence)
    return records

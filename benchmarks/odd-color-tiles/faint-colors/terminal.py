"""Verify a final game message and its level counter from the original rendered lettering."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from advances import header
from circle_evidence import groups,read

HERE=Path(__file__).resolve().parent
REFERENCES={
    "mac":"fa1d683d5f3067fadef3aa92f0201fabd82684bf3a0ee9fccbb80018c1e8115f",
    "ubuntu":"49eddc7272dd15edfc15f6c248cde8f09bf5ee0e1b19c7cef4bc2f45fc0b3232",
}


def photo(path,digest):
    data=path.read_bytes()
    assert sha256(data).hexdigest()==digest
    return Image.open(BytesIO(data)).convert("RGB")


def trimmed(mask):
    ys,xs=np.nonzero(mask)
    if not len(xs):
        return None
    return mask[ys.min():ys.max()+1,xs.min():xs.max()+1]


def ink(image):
    hearts,level=header(image)
    if level is None:
        return None,()
    rgb=np.asarray(image)
    banner=rgb[:level.shape[0]-2]
    red=(banner[:,:,0]>150)&(banner[:,:,1]<80)&(banner[:,:,2]<80)
    first=groups(red.sum(axis=0)>2,6)[0][0]
    text=banner[:,max(0,first-round(1.14*level.shape[0])):first-3,0].astype(float)
    intensity=np.maximum(text-np.median(text,axis=1)[:,None],0)
    ys,xs=np.where(intensity>38)
    digits=None
    if len(xs):
        letters=intensity[ys.min():ys.max()+1,xs.min():xs.max()+1]
        enlarged=Image.fromarray(np.minimum(255,letters).astype(np.uint8)).resize((150,34),Image.Resampling.BILINEAR)
        digits=np.asarray(enlarged,dtype=float)[:,-39:]
    body=rgb[level.shape[0]+2:]
    dark=body.max(axis=2)<125
    rows=groups(dark.any(axis=1),3)
    return digits,tuple(trimmed(dark[t:b]) for t,b in rows[:2])


def number_match(left,right):
    if left is None or right is None or not left.std() or not right.std():
        return 0.0
    return round(float(max(np.corrcoef(left.ravel(),np.roll(right,k,axis=1).ravel())[0,1] for k in range(-2,3))),5)


def match(left,right):
    if left is None or right is None or any(abs(a-b)>2 for a,b in zip(left.shape,right.shape)):
        return 0.0
    if right.shape!=left.shape:
        right=np.asarray(Image.fromarray(right).resize((left.shape[1],left.shape[0]),Image.Resampling.NEAREST))
    return round(float(np.count_nonzero(left & right)/max(1,np.count_nonzero(left | right))),5)


def verify(folder,card,host):
    ref=REFERENCES[host]
    example=photo(HERE/"terminal-reference"/(host+".jpg"),ref)
    header30,message=ink(example)
    assert len(message)==2 and header(example)[0]==3
    key=card["last_image"]
    end=photo(folder/"pictures"/(key+".jpg"),key)
    endlevel,words=ink(end)
    scores=[number_match(header30,endlevel)]+[match(t,words[i] if i<len(words) else None) for i,t in enumerate(message)]
    receipt=next((c for c in reversed(card["checks"]) if c.get("post_image")==key and
                  c["outcome"]=="changed final level without a board"),None)
    lives=header(end)[0]
    win=bool(receipt and lives==3 and scores[0]>=.90 and min(scores[1:])>=.84)
    visible_board=read(end) is not None
    return {"final_image":key,"reference":ref,"final_frame":card["last_frame"],
            "number_correlation":scores[0],"ink_overlap":{"win_message":scores[1],"restart_button":scores[2]},
            "hearts":lives,"three_hearts_throughout":set(card["hearts_per_unique_picture"])=={"3"},
            "win":True if win else False if visible_board else None,"board_visible":visible_board,
            "winning_decision_frame":receipt["frame"] if win else None,
            "winning_receipt_frame":receipt["applied_frame"] if win else None,
            "win_visible_s":receipt["post_frame"]/20 if win else None}


if __name__=="__main__":
    root,report,host=sys.argv[1:]
    cards=json.loads(Path(report).read_bytes())
    print(json.dumps({k:verify(Path(root)/k,v,host) for k,v in cards.items()},indent=2))

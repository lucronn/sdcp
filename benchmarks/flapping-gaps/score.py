"""Read the development fixture's printed Score: N from the archived JPEGs."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def mask_shape(mask):
    picture=Image.fromarray(mask.astype(np.uint8)*255)
    bounds=picture.getbbox()
    if bounds is None:
        raise ValueError("Empty scoreboard glyph")
    return np.asarray(picture.crop(bounds).resize((18,26), Image.Resampling.BILINEAR))>128


@lru_cache
def digits():
    for path in ("/System/Library/Fonts/Supplemental/Arial.ttf",
                 "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(path).is_file():
            font=ImageFont.truetype(path, 24)
            break
    else:
        raise ValueError("Install a scoreboard reference font")
    out=[]
    for label in "0123456789":
        sheet=Image.new("L",(45,45))
        ImageDraw.Draw(sheet).text((3,1),label,font=font,fill=255)
        out.append(mask_shape(np.asarray(sheet)>130))
    return out


def intervals(signal):
    for value, run in groupby(enumerate(signal),key=lambda p:bool(p[1])):
        if value:
            run=list(run)
            yield run[0][0],run[-1][0]+1


def score(im):
    w,h=im.size
    # Locate the label in the upper central portion; both registered viewports
    # use the same printed counter on the centered court.
    strip=np.asarray(im.crop((w//2-93,0,w//2+93,h//4)).convert("RGB"))
    dark=strip.max(axis=2)<78
    # At the taller viewport the one-pixel court border crosses the label.
    # Restore only ink supported on both sides of that full-width line.
    for y in np.flatnonzero(dark.mean(axis=1)>.85):
        if 0 < y < len(dark)-1:
            dark[y]=dark[y-1] & dark[y+1]
    for top,bottom in intervals(dark.any(axis=1)):
        if not 12<=bottom-top<=27:
            continue
        glyphs=list(intervals(dark[top:bottom].any(axis=0)))
        if len(glyphs)<7:
            continue
        # The colon after Score is two vertically separated marks, followed by a space.
        for i,(x,r) in enumerate(glyphs[:-1]):
            if i<4 or r-x>5 or glyphs[i+1][0]-r<4:
                continue
            if len(list(intervals(dark[top:bottom,x:r].any(axis=1))))!=2:
                continue
            result=0
            for x,r in glyphs[i+1:]:
                shape=mask_shape(dark[top:bottom,x:r])
                errors=[np.mean(shape!=ref) for ref in digits()]
                if min(errors)>.23:
                    return None
                result=10*result+int(np.argmin(errors))
            return result
    return None


def measure(folder):
    manifest=json.loads((folder/"pictures.json").read_bytes())
    turns=list(map(json.loads,(folder/"turns.jsonl").read_text().splitlines()))
    times={round(t*20):picture for request in manifest for t,picture in request["recent"]}
    cache={}
    changes=[]
    previous=None
    unknown=0
    for frame,key in sorted(times.items()):
        if key not in cache:
            raw=(folder/"pictures"/(key+".jpg")).read_bytes()
            if sha256(raw).hexdigest()!=key:
                raise ValueError("Camera digest mismatch")
            from io import BytesIO
            with Image.open(BytesIO(raw)) as im:
                cache[key]=score(im)
        value=cache[key]
        if value is None:
            unknown+=1
        elif value!=previous:
            changes.append(dict(frame=frame,seconds=frame/20,score=value,jpeg=key))
            previous=value
    receipt=json.loads((folder/"practice.json").read_bytes())
    return dict(peak=max((r["score"] for r in changes),default=None),changes=changes,
                camera_frames=len(times),unreadable=unknown,steps=len(turns),
                inputs=sum(t["tool"]!="skip" for t in turns),
                failures={k:receipt[k] for k in ("agent_errors","refused","dropped")})


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    print(json.dumps(measure(cli.parse_args().folder),indent=2))

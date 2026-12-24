"""Show the actual delivered board and the RGB squares the revised player remeasured."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]/"moving-lanes/transfer/decision-clock"))
from film import text, PAPER, INK, BASE, TRIAL

MUTED = "#afc1c4"
BORDER = "#43575d"


def show(game, audit, source):
    sys.path.insert(0,str(source.resolve()))
    from agent import game_thumbnail
    rows = json.loads(audit.read_bytes())["rows"]
    for row in rows:
        path = game/"pictures"/(row["jpeg"]+".jpg")
        raw = path.read_bytes()
        assert sha256(raw).hexdigest() == row["jpeg"]
        thumb = game_thumbnail(raw,600)
        xs,ys = row["xs"],row["ys"]
        r = row["radius"]
        dx,dy=xs[1]-xs[0],ys[1]-ys[0]
        box=(max(0,xs[0]-dx),max(0,ys[0]-dy),min(thumb.width,xs[-1]+dx+1),min(thumb.height,ys[-1]+dy+1))
        with Image.open(BytesIO(raw)) as im:
            native_box = tuple(round(v*im.size[i%2]/thumb.size[i%2]) for i,v in enumerate(box))
            left = ImageOps.contain(im.convert("RGB").crop(native_box),(570,432),Image.Resampling.LANCZOS)
        frame=Image.new("RGB",(1280,720),PAPER)
        d=ImageDraw.Draw(frame)
        text(d,45,34,"Which squares changed?",53,INK,True)
        text(d,46,114,"Game camera",26,INK,True)
        text(d,680,114,"Samples used to read the discs",26,INK,True)
        frame.paste(left,(45+(570-left.width)//2,175+(432-left.height)//2))
        for col,x in enumerate(xs):
            for level,y in enumerate(reversed(ys)):
                patch = np.asarray(thumb.crop((x-r,y-r,x+r+1,y+r+1)))
                rgb=tuple(map(int,np.median(patch,axis=(0,1))))
                px=695+col*68
                py=176+(5-level)*66
                d.rounded_rectangle((px,py,px+56,py+56),radius=7,fill=rgb,
                                    outline=TRIAL if col*6+level in row["changed"] else BORDER,
                                    width=6 if col*6+level in row["changed"] else 2)
        num=len(row["changed"])
        text(d,680,600,f"{num} remeasured",32,TRIAL,True)
        text(d,954,600,f"{42-num} reused",32,INK,True)
        text(d,45,653,f"Original camera at {row['frame']/20:.2f} seconds",21,MUTED)
        text(d,680,653,"Green outlines mark changed RGB samples.",21,MUTED)
        yield row,frame


def film(originals, audits, timings, source, output):
    output.parent.mkdir(exist_ok=True,parents=True)
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
         "-r","20","-i","-","-an","-c:v","libx264","-crf","20","-pix_fmt","yuv420p",
         "-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        def write(frame,count):
            rgb=frame.tobytes()
            for _ in range(count):
                proc.stdin.write(rgb)
        for board in ("development","transfer"):
            game=originals/(board+"-trial")
            audit=audits/(board+"-region.json")
            active=json.loads(audit.read_bytes())["active"]["turns"]
            for i,(row,frame) in enumerate(show(game,audit,source)):
                write(frame,4)
                if i==1 and board=="transfer":
                    write(frame,15)
                if i>=active+1:
                    write(frame,16)
                    break
        frame=Image.new("RGB",(1280,720),PAPER)
        d=ImageDraw.Draw(frame)
        text(d,45,40,"Before the winning drop",53,INK,True)
        text(d,47,132,"CPU time spent choosing every move up to and including that drop.",26,MUTED)
        text(d,48,235,"Board",27,INK,True)
        text(d,525,235,"Earlier player",27,BASE,True)
        text(d,897,235,"Revised player",27,TRIAL,True)
        for i,(name, label) in enumerate((("development","Dashed grid"),("transfer","Canvas board"))):
            y=317+i*90
            text(d,48,y,label,32,INK,True)
            case=timings["games"][name]["median_ms"]
            text(d,525,y,f"{case['release']['active_ms']:.0f} ms",36,BASE,True)
            text(d,897,y,f"{case['trial']['active_ms']:.0f} ms",36,TRIAL,True)
        text(d,47,551,"All 298 original controls matched.",34,INK,True)
        text(d,47,633,"Six paired runs per board on Mac. Both players received the same pictures.",22,MUTED)
        write(frame,88)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("originals","audits","timings","source","output"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    film(args.originals,args.audits,json.loads(args.timings.read_bytes()),args.source,args.output)

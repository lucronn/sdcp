"""Render the two original July games on their shared game clock. Requires Pillow and FFmpeg."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent


def turns(folder):
    with gzip.open(folder/"run.json.gz") as stream:
        return {r["frame"]:r for r in json.load(stream)["turns"]}


def bounds(board):
    cells=[i for i,c in enumerate(board) if c!="#"]
    if not cells:
        return (0,0,30,20)
    x=[c%30 for c in cells]
    y=[c//30 for c in cells]
    return (max(0,min(x)-1),max(0,min(y)-1),min(30,max(x)+2),min(20,max(y)+2))


def font(size):
    return ImageFont.load_default(size=size)


def render(parent,trial,old_pictures,new_pictures,target):
    ledgers=[turns(parent),turns(trial)]
    photos=[old_pictures,new_pictures]
    reference=next(r for r in ledgers[0].values() if r["frame"]==7384)
    assert ledgers[1][7384]["image_sha256"]==reference["image_sha256"]
    start=7384
    def event(rows):
        return next(r for f,r in rows.items() if f>start and r.get("hud",{}).get("floor")==51 and
                    r.get("maze_tiles") and r["maze_tiles"].count("@")==r["maze_tiles"].count(">")==1)
    entries=[event(rows) for rows in ledgers]
    end=max(r["frame"] for r in entries)
    viewport=[None,None]
    colors=("#ffcf8b","#8de3c8")
    target.parent.mkdir(exist_ok=True,parents=True)
    proc=subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
                          "-video_size","1060x486","-framerate","5","-i","pipe:0","-c:v","libx264","-crf","18",
                          "-pix_fmt","yuv420p","-movflags","+faststart",str(target)],stdin=subprocess.PIPE)
    try:
        for frame in range(start,end+4,4):
            sheet=Image.new("RGB",(1060,486),"#162127")
            pen=ImageDraw.Draw(sheet)
            pen.text((20,10),"One different move on floor 50",font=font(28),fill="white")
            pen.text((21,47),f"{(frame-start)/20:.1f} game seconds since the choice",font=font(17),fill="#ccd7d5")
            for i,rows in enumerate(ledgers):
                row=rows[frame]
                digest=row["image_sha256"]
                photo=photos[i]/(digest+".jpg")
                assert sha256(photo.read_bytes()).hexdigest()==digest
                board=row.get("maze_tiles") or ""
                hud=row.get("hud") or {}
                if board.count("@")==board.count(">")==1:
                    viewport[i]=bounds(board)
                x=18+524*i
                with Image.open(photo) as im:
                    im=im.convert("RGB")
                    width,height=im.size
                    tile=min(width/30,height/22)
                    left,top=(width-30*tile)/2,(height-20*tile)/2
                    r=viewport[i] or (0,0,30,20)
                    box=(round(left+r[0]*tile),round(top+r[1]*tile),round(left+r[2]*tile),round(top+r[3]*tile))
                    part=ImageOps.contain(im.crop(box),(505,253),method=Image.Resampling.LANCZOS)
                    sheet.paste(part,(x+(505-part.width)//2,113+(253-part.height)//2))
                pen.text((x+2,81),("Previous player   /   Down","Trial   /   Right")[i],font=font(22),fill=colors[i])
                if hud:
                    pen.text((x+2,383),f"Floor {hud['floor']}      Food {hud['nutrients']}      Charge {hud['battery']}",
                             font=font(22),fill="white")
            pen.text((20,441),"Same pictures and decisions for the first 1,845 turns.",font=font(17),fill="#ccd7d5")
            proc.stdin.write(sheet.tobytes())
        sheet=Image.new("RGB",(1060,486),"#162127")
        pen=ImageDraw.Draw(sheet)
        pen.text((35,84),"Charge on arrival at floor 51",font=font(31),fill="white")
        for i,r in enumerate(entries):
            pen.text((35+i*500,184),("Previous player","Trial")[i],font=font(24),fill=colors[i])
            hud=r["hud"]
            pen.text((35+i*500,234),f"{hud['battery']} charge",font=font(46),fill="white")
            pen.text((35+i*500,314),f"{hud['nutrients']} food",font=font(23),fill="#ccd7d5")
        for _ in range(9):
            proc.stdin.write(sheet.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("FFmpeg did not finish the clip")


if __name__=="__main__":
    render(*(Path(p) for p in sys.argv[1:]))

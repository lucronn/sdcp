"""Draw native read intervals and replay the predeclared first Ubuntu game pair."""
from hashlib import sha256
import json
import math
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
COMMON = run_path(str(HERE.parent/"film.py"))
picture, text, index = (COMMON[k] for k in ("picture","text","index"))
PAPER, INK, GREEN, GRAY = (COMMON[k] for k in ("PAPER","INK","GREEN","GRAY"))
BLUE = "#345b9a"
SIZE = (1120,632)


def load(path):
    return json.loads(path.read_bytes())


def intervals(frame, pair, fraction):
    draw = ImageDraw.Draw(frame)
    text(draw,(38,19),"What changed inside the reader?",41,True)
    text(draw,(40,83),"First paired Ubuntu trace  ·  same menu picture",24,color=GRAY)
    limit = math.ceil(max(r["decision_ms"] for r in pair.values())/10)*10
    left, right = 233, 1047
    pos = lambda ms: left + (right-left)*ms/limit
    now = limit*fraction
    for n in range(0,limit+1,10):
        x = round(pos(n))
        draw.line((x,177,x,468),fill="#dcded9")
        text(draw,(x-10,145),str(n),17,color=GRAY)
    text(draw,(46,143),"Elapsed ms",21,True)
    for i,(role,title) in enumerate((("previous","Serial"),("trial","Paired"))):
        row = pair[role]
        y=199+146*i
        text(draw,(40,y+1),title,30,True)
        text(draw,(41,y+45),f'{row["decision_ms"]:.0f} ms total',22,color=GRAY)
        serial = role=="previous"
        for c in row["calls"]:
            start,end = c["start_ms"],min(c["end_ms"],now)
            if end<=start:
                continue
            higher = (pair["previous"]["calls"].index(c)%2==1) if serial else c["lane"]==1
            top=y+9+(41 if higher else 0)
            draw.rounded_rectangle((pos(start),top,max(pos(start)+1,pos(end)),top+29),
                                   radius=4, fill=BLUE if higher else GREEN)
        if now>=row["decision_ms"]:
            x=pos(row["decision_ms"])
            draw.line((x,y+2,x,y+85),fill=INK,width=3)
    for y,color,label in ((500,GREEN,"Original contrast"),(548,BLUE,"Higher contrast")):
        draw.rounded_rectangle((42,y+4,65,y+24),radius=3,fill=color)
        text(draw,(80,y-2),label,22,color=GRAY)
    text(draw,(426,502),"Bars mark actual calls to the English reader.",23)
    text(draw,(426,550),"The black line marks the button decision.",23)


def render(archive_root, movie, poster):
    raw = (HERE.parent/"ubuntu-opening.jpg").read_bytes()
    measured = load(HERE/"ubuntu-readings.json")
    assert sha256(raw).hexdigest()==measured["camera"] and measured["identical"]
    pair = measured["pairs"][0]
    result = load(HERE/"ubuntu-games.json")
    first = result["pairs"][0]
    assert first["mode"]=="serif" and first["opening"]==measured["camera"]
    with Image.open(HERE.parent/"ubuntu-opening.jpg") as im:
        opening=im.convert("RGB")
        full=opening.resize((510,331),Image.Resampling.LANCZOS)
        labels=opening.crop((542,307,970,384)).resize((514,92),Image.Resampling.LANCZOS)
    feeds={r:index(archive_root/"serif"/r) for r in ("previous","trial")}
    movie.parent.mkdir(parents=True,exist_ok=True)
    snapshot=Image.new("RGB",SIZE,PAPER)
    intervals(snapshot,pair,1)
    snapshot.save(poster)
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x632",
         "-r","20","-i","pipe:","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p",
         "-movflags","+faststart",str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for n in range(300):
            frame=Image.new("RGB",SIZE,PAPER)
            draw=ImageDraw.Draw(frame)
            if n<70:
                text(draw,(38,22),"Read the button before the first flash.",42,True)
                text(draw,(40,86),"Original opening picture from the Ubuntu practice camera",24,color=GRAY)
                frame.paste(full,(37,172))
                frame.paste(labels,(571,185))
                text(draw,(575,311),"Two buttons. Two contrasts each.",26,True)
                text(draw,(575,376),"Both readings of a label must agree.",24)
                text(draw,(575,424),"Two matching buttons? Wait.",24)
                text(draw,(38,547),"The game clock keeps running while the player reads.",26,color=GRAY)
            elif n<189:
                intervals(frame,pair,min(1,(n-70)/92))
            else:
                tick=4 if n<196 else 8 if n<232 else 9+n-232
                text(draw,(37,19),"What reached the player?",40,True)
                caption = "Frame 8 held for inspection" if tick==8 else f"original camera at {tick/20:.2f} s"
                text(draw,(38,81),f"First Ubuntu game pair  ·  {caption}",24,color=GRAY)
                for i,role in enumerate(("previous","trial")):
                    x=35+i*554
                    title=("Serial reads","Paired reads")[i]
                    text(draw,(x,140),title,26,True)
                    if tick in feeds[role]:
                        path=archive_root/"serif"/role/"pictures"/(feeds[role][tick]+".jpg")
                        frame.paste(picture(path,(501,325)),(x,193))
                    else:
                        draw.rectangle((x,193,x+500,517),fill="#e8e6e2")
                        text(draw,(x+42,334),"Camera update missing",25,True,color=GRAY)
                    count=result["complete_games"][role]
                    text(draw,(x,546),f"{count} of 4 games kept all 596 pictures",22,True)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")


if __name__=="__main__":
    render(*(Path(v).resolve() for v in sys.argv[1:]))

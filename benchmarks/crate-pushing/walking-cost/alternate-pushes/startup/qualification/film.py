"""Show the three consecutive games side by side, with the observed key and character movement."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw
from circuit import CASES, CRATES, read

movie = run_path(str(CRATES/"movie.py"))
photo = run_path(str(CRATES/"score.py"))["photograph"]
font = movie["label_font"]
BG, INK, MUTED, GREEN, BROWN = "#f5f3ec","#152f31","#485e5e","#156447","#8a4c29"
NAMES = ("Standard arrows","Both axes reversed","Left and right reversed")


@lru_cache(maxsize=160)
def panel(path):
    assert sha256(path.read_bytes()).hexdigest()==path.stem
    with Image.open(path) as im:
        return im.convert("RGB").resize((376,315),Image.Resampling.LANCZOS)


@lru_cache(maxsize=200)
def player(path):
    return photo(path,path.stem)["player"]


def events(folder, score):
    rows=[json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
    moves={}
    keys=[]
    for before,after in zip(rows,rows[1:]):
        if before["tool"]!="press_key":
            continue
        accepted=after["previous"]
        assert accepted["ok"]
        keys.append(accepted["run_frame"])
        tick=after["frame"]
        if tick>=score["win"]["frame"]:
            continue
        files=[folder/"pictures"/(t["image_sha256"]+".jpg") for t in (before,after)]
        (x,y),(nx,ny)=map(player,files)
        dx,dy=nx-x,ny-y
        if max(abs(dx),abs(dy))<=4:
            direction="no movement"
        elif abs(dx)>abs(dy):
            direction="right" if dx>0 else "left"
        else:
            direction="down" if dy>0 else "up"
        key=before["key"]
        if direction!="no movement":
            assert score["physical_to_pictured"][key].lower()=="arrow"+direction
        moves[tick]=[key.removeprefix("Arrow"),direction]
    return moves,keys


def render(root, measurement, dest, receipt):
    r=read(measurement)
    assert r["passed"]
    scores=r["roles"]["candidate"]["rooms"]
    cameras=[]
    for room in CASES:
        folder=root/"candidate/games"/room
        moves,keys=events(folder,scores[room])
        cameras.append((movie["pictures"](folder),moves,keys,scores[room]))
    assert len({c[0][1].stem for c in cameras})==1
    stop=max(c[3]["win"]["frame"] for c in cameras)+1
    title,heading,body,small=font(40,True),font(25,True),font(22),font(17)
    dest.parent.mkdir(exist_ok=True,parents=True)
    cmd=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
         "-s","1200x672","-r","20","-i","-","-an","-c:v","libx264","-crf","18","-preset","veryfast",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    frames=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for tick in range(1,stop+1):
            im=Image.new("RGB",(1200,672),BG)
            d=ImageDraw.Draw(im)
            d.text((24,18),"What if the controls change between games?",font=title,fill=INK)
            d.text((26,77),"One player played these rooms in order. Each opened with the same picture and instructions.",font=body,fill=MUTED)
            for i,(pictures,moves,keys,score) in enumerate(cameras):
                x=24+388*i
                d.text((x,138),f"Game {i+1}",font=small,fill=MUTED)
                d.text((x,166),NAMES[i],font=heading,fill=INK)
                im.paste(panel(pictures[tick]),(x,209))
                receipts=[t for t in moves if t<=tick]
                if tick>=score["win"]["frame"]:
                    d.text((x,542),f"Won in {score['win']['seconds']:.1f} s",font=heading,fill=GREEN)
                elif receipts:
                    key,direction=moves[receipts[-1]]
                    label="No movement" if direction=="no movement" else "Moved "+direction
                    d.text((x,542),f"{key} key  /  {label}",font=body,fill=BROWN if direction=="no movement" else INK)
                else:
                    d.text((x,542),"Waiting for the first move",font=body,fill=MUTED)
                count=bisect_right(keys,tick)
                unit="press" if count==1 else "presses"
                d.text((x,582),f"{count} arrow {unit}",font=small,fill=MUTED)
            if tick==stop:
                line=f"All three won. Total presses fell from {r['roles']['selected']['presses']} to {r['roles']['candidate']['presses']}."
            else:
                line=f"Original game clock   {tick/20:.2f} s"
            d.text((25,625),line,font=body,fill=INK)
            repeat=28 if tick==1 else 47 if tick==stop else 3 if tick<32 else 1
            data=im.tobytes()
            for _ in range(repeat):
                proc.stdin.write(data)
            frames+=repeat
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")
    receipt.write_text(json.dumps(dict(opening=cameras[0][0][1].stem,frames=frames,rate=20,
                                       sha256=sha256(dest.read_bytes()).hexdigest(),rooms=list(CASES)),indent=2)+"\n")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("root","measurement","dest","receipt"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    render(a.root,a.measurement,a.dest,a.receipt)

"""Show the two consecutive remapped games using their original organizer pictures and receipts."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json
import subprocess

from PIL import Image, ImageDraw
from circuit import BENCH, ROOMS, read, write

font = run_path(str(BENCH / "crate-pushing/movie.py"))["label_font"]
WIDTH, HEIGHT = 1080, 650
PAPER, INK, MUTED, GREEN = "#f6f3e9", "#192f33", "#435b5b", "#0d674a"

@lru_cache(maxsize=165)
def board(path):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as im:
        w,h = im.size
        x,y = (w-406)//2, (h-406)//2
        return im.convert("RGB").crop((x,y,x+406,y+406)).resize((360,360), Image.Resampling.LANCZOS)

def camera(folder):
    ticks = {round(t*20):folder / "pictures" / (key+".jpg") for p in read(folder / "pictures.json") for t,key in p["recent"]}
    rows = [json.loads(l) for l in (folder / "turns.jsonl").read_bytes().splitlines()]
    events = {}
    for a,b in zip(rows,rows[1:]):
        ack = b["previous"]
        if a["tool"] not in ("press_key","sequence") or not ack.get("ok") or any(ack.get(k) for k in ("error","dropped","replaced","notice")):
            continue
        if a["tool"] == "press_key":
            label = a["params"]["key"].removeprefix("Arrow").upper()
        else:
            seq = [k.removeprefix("Arrow").upper() for step in a["params"].get("steps",[]) for k in step.get("keys",[])]
            if not seq:
                continue
            label = " + ".join(seq)
        events[ack["run_frame"]] = label
    return ticks,events

def render(root,report,out,receipt):
    results = read(report)["players"]
    title,head,body,small = font(38,True),font(24,True),font(21),font(17)
    out.parent.mkdir(parents=True,exist_ok=True)
    cmd = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x650","-r","20","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    frames,clips = 0,[]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for index,room in enumerate(("field-b","field-c"),2):
            players = {}
            for role in ("selected","candidate"):
                pic,keys = camera(root / role / "games" / room)
                row = results[role]["games"][room]
                players[role] = (pic,keys,[e["confirmed_frame"] for e in row["events"]])
            common = sorted(set(players["selected"][0]) & set(players["candidate"][0]))
            assert len(common) > 500
            first,last = common[0],common[-1]
            timeline = [first]*15 + [t for t in common if t <= 60 or t % 6 == 0] + [last]*20
            down = ROOMS[room][0][1].upper()
            clips.append(dict(game=room,down=down,start=first,end=last,output_frames=len(timeline)))
            for t in timeline:
                img = Image.new("RGB",(WIDTH,HEIGHT),PAPER)
                d = ImageDraw.Draw(img)
                d.text((30,18), "The next game changed the controls",font=title,fill=INK)
                desc = f"Game {index} of 3. The instructions assign {down} to turn down."
                if index == 3:
                    desc += " All four letters changed meaning."
                d.text((31,72), desc,font=body,fill=MUTED)
                for col,(role,(pics,keys,pickups)) in enumerate(players.items()):
                    x = 65 + col*520
                    d.text((x,126),"Previous download" if role=="selected" else "New notebook",font=head,fill=INK)
                    img.paste(board(pics[t]),(x,170))
                    d.text((x,545),f"Apples   {bisect_right(pickups,t)}",font=head,fill=GREEN)
                    pos = bisect_right(list(keys),t)
                    key = list(keys.values())[pos-1] if pos else "none"
                    d.text((x,581),"Last key sent   "+key,font=body,fill=MUTED)
                d.text((30,621),f"Game clock   {t/20:.2f} s",font=small,fill=MUTED)
                proc.stdin.write(img.tobytes())
            frames += len(timeline)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the captured games")
    write(receipt, dict(sha256=sha256(out.read_bytes()).hexdigest(),width=WIDTH,height=HEIGHT,frames=frames,fps=20,clips=clips))

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root","report","out","receipt"):
        p.add_argument(n,type=Path)
    render(**vars(p.parse_args()))

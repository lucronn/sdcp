"""Cut a two-part comparison from original organizer JPEGs and accepted input receipts."""
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
font = run_path(str(HERE.parents[1] / "crate-pushing/movie.py"))["label_font"]
WIDTH, HEIGHT, FPS = 1080, 660, 20
PAPER, INK, DIM, GREEN = "#f7f5ef", "#182c34", "#43565e", "#096846"


def camera(root, name, analysis):
    game = root / name / "game"
    packets = json.loads((game / "pictures.json").read_bytes())
    pictures = {round(t*20):game/"pictures"/(key+".jpg") for p in packets for t,key in p["recent"]}
    turns = [json.loads(l) for l in (game/"turns.jsonl").read_text().splitlines()]
    events = {}
    for a,b in zip(turns,turns[1:]):
        receipt = b["previous"]
        if a["tool"]=="press_key" and receipt.get("ok") and receipt["tool"]=="press_key":
            events[receipt["run_frame"]] = a["params"]["key"].removeprefix("Arrow")
    moves = json.loads((analysis/(name+".json")).read_bytes())
    return pictures,events,[m["frame"] for m in moves]


@lru_cache(maxsize=192)
def board(path, side):
    assert sha256(path.read_bytes()).hexdigest()==path.stem
    with Image.open(path) as image:
        x = 420 - 24*side
        y = 197
        return image.convert("RGB").crop((x-5,y-5,x+48*side+5,y+48*side+5)).resize((318,318),Image.Resampling.LANCZOS)


def film(live, analysis, destination, receipt):
    results = json.loads((analysis/"results.json").read_bytes())["games"]
    chapters = [
        (3, ["3-tile-selected","3-tile-trial"], ["Previous download","New notebook"],
         "The previous player made zero moves", "Both notebooks got the same board and the same keyboard instructions."),
        (4, ["4-tile-trial","4-gap-trial"], ["Arrows move the tile","Arrows move the gap"],
         "One setting reverses all four arrows", "The new notebook sees the same instructions in both games."),
    ]
    title,heading,body,small = font(44,True),font(31,True),font(25),font(22)
    destination.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    clips = []
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}",
           "-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
           "-movflags","+faststart",str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for side, names, headings, headline, sub in chapters:
            cameras = [camera(live,n,analysis) for n in names]
            final = max(round(20*(results[n]["won_s"] or (30 if side==4 else 0))) for n in names)
            start = max(min(c[0]) for c in cameras)
            end = min(final+3, *(max(c[0]) for c in cameras))
            timeline = [start]*25 + list(range(start,end+1,2)) + [end]*30
            first_change = None
            if side==4:
                a,b = [results[n]["first_swap"] for n in names]
                if a and b and a["key"]==b["key"]:
                    first_change = max(a["frame"],b["frame"])
                    pos = next(i for i,t in enumerate(timeline) if t>=first_change)
                    timeline[pos:pos] = [timeline[pos]]*30
                    directions = {1:"right",-1:"left",side:"down",-side:"up"}
                    da,db = [directions[e["after"].index(0)-e["before"].index(0)] for e in (a,b)]
                    first_press = f'The first {a["key"].removeprefix("Arrow")} press moved the gap {da} in one game and {db} in the other.'
            clips.append(dict(names=names,start_game_frame=start,end_game_frame=end,frames=len(timeline)))
            for t in timeline:
                im = Image.new("RGB",(WIDTH,HEIGHT),PAPER)
                d = ImageDraw.Draw(im)
                d.text((42,24),headline,font=title,fill=INK)
                caption = first_press if first_change is not None and t>=first_change else sub
                d.text((44,85),caption,font=body,fill=DIM)
                d.line((43,131,1037,131),fill="#bac8bf",width=2)
                for idx,(pics,keys,swaps) in enumerate(cameras):
                    x = (69,590)[idx]
                    d.text((x,150),headings[idx],font=heading,fill=INK)
                    tick = max(frame for frame in pics if frame<=t)
                    im.paste(board(pics[tick],side),(x+31,206))
                    key_times = list(keys)
                    pos = bisect_right(key_times,t)
                    key = keys[key_times[pos-1]] if pos else "none"
                    d.text((x,540),"Last key   "+key,font=body,fill=DIM)
                    win = results[names[idx]]["won_s"]
                    count_moves = bisect_right(swaps,t)
                    status = f"Solved at {win:.1f} s" if win is not None and t>=round(win*20) else f"{count_moves} confirmed moves"
                    d.text((x,578),status,font=heading,fill=GREEN if count_moves else INK)
                d.text((44,630),f"Organizer camera  /  {side} × {side}    ·    Game clock  {t/20:.2f} s    ·    Playback  2×",font=small,fill=DIM)
                encoder.stdin.write(im.tobytes())
                count += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")
    receipt.write_text(json.dumps(dict(sha256=sha256(destination.read_bytes()).hexdigest(),width=WIDTH,
                                      height=HEIGHT,fps=FPS,frames=count,clips=clips),indent=2)+"\n")


if __name__ == "__main__":
    film(*(Path(s).resolve() for s in sys.argv[1:]))

"""Play the two original cameras on the same game clock with accepted key counts."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
from PIL import Image, ImageDraw
from play import CRATES, CASES

movie = run_path(str(CRATES/"movie.py"))
font = movie["label_font"]


@lru_cache(maxsize=96)
def pictured(path):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as frame:
        return frame.convert("RGB").resize((516,432),Image.Resampling.LANCZOS)


def render(root, results, output, receipt):
    games = json.loads(results.read_bytes())["cases"]
    case = max((k for k in CASES if k!="mirrored" and all(v["win"] for v in games[k].values())),
               key=lambda k:games[k]["previous"]["presses"]-games[k]["candidate"]["presses"])
    cameras = []
    for role in ("previous","candidate"):
        game = root/(case+"-"+role)
        turns = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
        keys = [b["previous"]["run_frame"] for a,b in zip(turns,turns[1:]) if a["tool"]=="press_key"]
        row = games[case][role]
        assert len(keys) == row["presses"]
        cameras.append((movie["pictures"](game),keys,row))
    stop = max(row["win"]["frame"] for _,_,row in cameras)
    output.parent.mkdir(exist_ok=True,parents=True)
    title,heading,label,small = font(35,True),font(25,True),font(22),font(17)
    ink,muted,bg = "#172e29","#45605a","#f7f5ee"
    command = ["ffmpeg","-y","-hide_banner","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x680",
               "-r","20","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18",
               "-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for tick in range(1,stop+2):
            im = Image.new("RGB",(1120,680),bg)
            draw = ImageDraw.Draw(im)
            draw.text((25,18),"How many steps to park four crates?",font=title,fill=ink)
            draw.text((26,66),"Yellow crates go on the red dots. Walking and pushing each cost one turn.",font=label,fill=muted)
            for i,(frames,keys,row) in enumerate(cameras):
                left=26+551*i
                draw.text((left,117),("Public player","Counts walks and pushes")[i],font=heading,fill=ink)
                im.paste(pictured(frames[tick]),(left,159))
                count=bisect_right(keys,tick)
                draw.text((left,600),f"{count} arrow presses",font=heading,fill=ink)
                win=row["win"]
                if tick>=win["frame"]:
                    draw.text((left+514,602),f"Won in {win['seconds']:.1f} s",font=label,fill="#125d45",anchor="rt")
            draw.text((27,646),f"Same starting picture   /   Boxoban {case}   /   Game clock {tick/20:.2f} s",font=small,fill=muted)
            repeats=24 if tick==1 else 52 if tick==stop+1 else 1
            data=im.tobytes()
            for _ in range(repeats):
                proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")
    pin = dict(case=case,opening=games[case]["previous"]["opening"],last_game_frame=stop+1,
               frames=stop+1+23+51,rate=20,sha256=sha256(output.read_bytes()).hexdigest(),
               panels={r:dict(presses=v["presses"],first_win_frame=v["win"]["frame"]) for r,v in games[case].items()})
    receipt.write_text(json.dumps(pin,indent=2)+"\n")
    print(pin)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("root","results","output","receipt"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.root,a.results,a.output,a.receipt)

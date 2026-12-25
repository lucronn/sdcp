"""Play complete public-download cameras in sync on their original frame numbers."""
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
shared = run_path(str(HERE/"film.py"))
picture, text, index, load = (shared[k] for k in ("picture","text","index","load"))
PAPER, INK, GREEN, GRAY = (shared[k] for k in ("PAPER","INK","GREEN","GRAY"))


def render(root, output):
    pair = load(HERE/"public-game.json")["serif"]
    roles = ("previous","trial")
    assert pair["previous"]["opening"]==pair["trial"]["opening"]
    assert pair["previous"]["seed"]==pair["trial"]["seed"]
    assert [pair[r]["rounds"] for r in roles]==[0,6]
    feeds = {r:index(root/r) for r in roles}
    turns = {r:[json.loads(line) for line in (root/r/"turns.jsonl").read_bytes().splitlines()] for r in roles}
    assert all(sorted(feed)==list(range(1,597)) for feed in feeds.values())
    assert all(sum(v["tool"]=="click" for v in turns[r])==pair[r]["clicks"] for r in roles)
    with Image.open(root/"trial"/"pictures"/(pair["trial"]["opening"]+".jpg")) as im:
        w,h=im.size
        box=(round(.355*w),round(.312*h),round(.645*w),round(.390*h))
        labels=im.convert("RGB").crop(box).resize((445,78),Image.Resampling.LANCZOS)
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x632","-r","20",
         "-i","pipe:","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for n in range(326):
            tick=min(596,1+round(max(0,n-42)*2.5))
            finished=tick==596
            frame=Image.new("RGB",(1120,632),PAPER)
            draw=ImageDraw.Draw(frame)
            if n<42:
                title="The start button got a new name."
                subtitle="The instructions say which of the two buttons to click. Same seed and screen on Mac."
            elif not finished:
                title="One player is still reading the menu."
                subtitle=f"Game clock  {tick/20:.2f} s  ·  original cameras at 2.5× speed"
            else:
                title="Same 30 seconds. Zero rounds and six."
                subtitle="Both players received all 596 pictures. The round counts come from those pictures."
            text(draw,(35,19),title,40,True)
            text(draw,(37,83),subtitle,23,color=GRAY)
            for i,role in enumerate(roles):
                x=35+554*i
                text(draw,(x,141),("Current practice download","Experimental text reader")[i],26,True)
                frame.paste(picture(root/role/"pictures"/(feeds[role][tick]+".jpg"),(501,325)),(x,190))
                clicks=sum(v["tool"]=="click" for v in turns[role] if v["frame"]<=tick)
                caption=f"{clicks} click"+("" if clicks==1 else "s")
                if finished:
                    caption+=f"  ·  {pair[role]['rounds']} rounds"
                if n<42:
                    frame.paste(labels,(x+28,529))
                else:
                    text(draw,(x,548),caption,26,True,color=GREEN if i else INK)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Encoding failed")


if __name__=="__main__":
    render(*(Path(v).resolve() for v in sys.argv[1:]))

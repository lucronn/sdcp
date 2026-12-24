"""Render both original cameras at their recorded game times, with two pauses at the opening."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
W, H, FPS = 1160, 650, 20
PAPER, INK, GRAY, GREEN = "#f5f3e9", "#142e29", "#4b5a54", "#076448"


@lru_cache(maxsize=12)
def face(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def camera(directory):
    packets = json.loads((directory/"pictures.json").read_bytes())
    return {round(t*FPS):key for p in packets for t,key in p["recent"]}


@lru_cache(maxsize=96)
def panel(path, bounds, mark):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as frame:
        cropped = frame.convert("RGB").crop(bounds)
    if mark:
        x,y = mark[0]-bounds[0],mark[1]-bounds[1]
        pen = ImageDraw.Draw(cropped)
        pen.ellipse((x-31,y-31,x+31,y+31),outline="#ffffff",width=4)
        pen.ellipse((x-35,y-35,x+35,y+35),outline="#154437",width=3)
    return ImageOps.contain(cropped,(526,303),method=Image.Resampling.LANCZOS)


def render(records, result, dest):
    data = json.loads(result.read_bytes())
    pair = data["pairs"]["13"]
    old,new = (data["games"]["13-"+role] for role in ("parent","trial"))
    dirs = [records/"13-parent",records/"13-trial"]
    times = list(map(camera,dirs))
    win = new["win"]["frame"]
    walk = new["first_walk"]
    key = new["opening"]
    assert old["opening"] == key and old["arrows"] == 0 and walk["exposed_target"]
    assert pair["trial_win"] == new["win"]
    # Show the movable part of this real layout and the original game's finish text.
    room = (251,383,930,814)
    finish = (220,235,990,645)
    end = win + 45
    dest.parent.mkdir(parents=True,exist_ok=True)
    command = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
               "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","18",
               "-movflags","+faststart",str(dest)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i in range(end+105):
            if i < 47:
                tick = 1
            elif i < 47 + walk["pictured"]:
                tick = i - 46
            elif i < 102 + walk["pictured"]:
                tick = walk["pictured"]
            else:
                tick = min(end, i - 101)
            frame = Image.new("RGB",(W,H),PAPER)
            draw = ImageDraw.Draw(frame)
            if tick < walk["pictured"]:
                heading,detail = "Four crates. Three visible targets.", "The blue player covers one square. Both notebooks see the same opening."
            elif tick < win:
                heading,detail = "One step reveals the fourth target.", "The player moves right. A target appears at its old position. All four crates stay put."
            else:
                heading,detail = "All four crates parked.", f"The new player finished in {win/FPS:.1f} game seconds. The previous notebook waited for all 30."
            draw.text((29,21),heading,font=face(45,True),fill=INK)
            draw.text((31,86),detail,font=face(23),fill=GRAY)
            for side,(folder,mapping,label) in enumerate(zip(dirs,times,("Previous notebook","With the observation step"))):
                x = 31+side*566
                draw.text((x,151),label,font=face(24,True),fill=GREEN if side else INK)
                draw.rounded_rectangle((x,198,x+531,511),radius=7,fill="#252c29")
                key = mapping[tick]
                mark = tuple(walk["source"]) if tick <= walk["pictured"] else None
                img = panel(folder/"pictures"/(key+".jpg"),finish if side and tick>=win else room,mark)
                frame.paste(img,(x+(531-img.width)//2,198+(313-img.height)//2))
            clock_label = "Opening paused" if i < 47 else "Reveal paused" if 47+walk["pictured"] <= i < 102+walk["pictured"] else "Synchronized cameras"
            draw.text((31,544),f"{clock_label}   ·   {tick/FPS:.2f} s on the game clock",font=face(24,True),fill=INK)
            draw.text((31,594),"Sokoban practice   /   Original Mac game pictures and accepted keyboard inputs",font=face(20),fill=GRAY)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("records","result","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.records,a.result,a.output)

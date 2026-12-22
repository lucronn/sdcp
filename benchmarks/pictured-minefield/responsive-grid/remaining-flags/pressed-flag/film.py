"""Render the matched 459-pixel game pictures and the witnessed flag-mode press."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from film import Camera, font
sys.path.insert(0, str(HERE.parent / "unchanged-squares"))
from outcomes import references
from results import study_headings
from referee import tiles


@lru_cache(maxsize=128)
def counts(camera, key):
    board = tiles(np.asarray(camera.image(key), dtype=np.int16), *camera.bounds)
    assert "unknown" not in board
    return board.count("open"), board.count("flag")


def render(previous, trial, destination):
    extra = [*study_headings(), *references(HERE)]
    old, new = [Camera(folder, extra_headings=extra) for folder in (previous, trial)]
    receipts = [json.loads((folder / "gateway.json").read_bytes()) for folder in (previous,trial)]
    digests = [json.loads((folder / "host.json").read_bytes())["notebook"] for folder in (previous,trial)]
    assert digests == [json.loads((HERE.parent/"dotted-hint-zero/builds.json").read_bytes())["trial"]["notebook"],
                       json.loads((HERE/"builds.json").read_bytes())["trial"]["notebook"]]
    assert old.first == new.first and receipts[0]["seed"] == receipts[1]["seed"]
    assert counts(old,old.clock[1040]) == (73,3) and counts(new,new.clock[1040]) == (80,20)
    assert sha256(new.pictures[new.clock[1040]]).hexdigest() == sha256((HERE/"mac-win.jpg").read_bytes()).hexdigest()
    width, height, fps = 1000, 750, 5
    process = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{width}x{height}","-r",str(fps),"-i","-","-an","-c:v","libx264","-threads","1",
        "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)], stdin=subprocess.PIPE)
    timepoints = [("clues",t) for t in range(532,633,4)]
    timepoints += [("button",640)]*13 + [("flags",t) for t in range(644,1030,12)] + [("win",1040)]*17
    try:
        for section, tick in timepoints:
            page = Image.new("RGB",(width,height),"#10202c")
            draw = ImageDraw.Draw(page)
            if section == "button":
                draw.text((32,27),"The flag button moved one pixel",font=font(36),fill="white")
                draw.text((33,88),"One press in the game, before and after.",font=font(23),fill="#d6e1e8")
                for x, frame, name, color in ((34,632,"Before pressing","#f3b78a"),(526,640,"After pressing","#80dcc0")):
                    picture = new.image(new.clock[frame])
                    shot = picture.crop((0,606,106,659)).resize((424,212),Image.Resampling.NEAREST)
                    page.paste(shot,(x,233))
                    draw.text((x,180),name,font=font(27),fill=color)
                draw.text((34,487),"The button sank. The flag stayed in place.",font=font(30),fill="white")
                draw.text((35,541),"134 of 137 red pixels matched at the same coordinates.",font=font(23),fill="#d6e1e8")
            else:
                title = {"clues":"The count proves seven squares safe","flags":"Placing the 17 remaining flags",
                         "win":"The game calls the win"}[section]
                draw.text((32,19),title,font=font(35),fill="white")
                speed = "  ·  3× playback" if section == "flags" else ""
                draw.text((34,72), f"Same starting board on Mac  ·  {tick/20:.1f} game seconds{speed}",
                          font=font(22),fill="#c7d7e1")
                for x, camera, name, color in ((32,old,"Earlier player","#f3b78a"),(530,new,"With both fixes","#80dcc0")):
                    draw.text((x,119),name,font=font(25),fill=color)
                    key = camera.clock[tick]
                    crop = camera.image(key).crop(camera.box)
                    scale = min(436/crop.width,498/crop.height)
                    size = (round(crop.width*scale),round(crop.height*scale))
                    page.paste(crop.resize(size,Image.Resampling.LANCZOS),(x,165))
                    safe, flags = counts(camera,key)
                    draw.text((x,686),f"{safe}/80 safe   ·   {flags}/20 flags",font=font(24),fill=color)
            process.stdin.write(page.tobytes())
    finally:
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Video encoding failed")
    return {"frames":len(timepoints),"fps":fps,"seconds":len(timepoints)/fps,"opening":old.first,
            "seed":receipts[0]["seed"],"notebooks":digests,
            "sha256":sha256(destination.read_bytes()).hexdigest()}


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("previous","candidate","output"):
        cli.add_argument(name,type=Path)
    opts=cli.parse_args()
    print(json.dumps(render(opts.previous,opts.candidate,opts.output),indent=2))

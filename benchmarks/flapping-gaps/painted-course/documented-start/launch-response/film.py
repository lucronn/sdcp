"""Render the two complete April 30 cameras and freeze the two measured actor decisions."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image,ImageDraw
from trials import HERE,STUDY,load

sys.path.insert(0,str(STUDY))
from audit import frames
font=run_path(str(STUDY.parent/"court-and-opening/film.py"))["font"]


def film(root, audit, boxes, output):
    audit = load(audit)["april30"]
    boxes = load(boxes)
    roles = ("parent","revised")
    folders = {role:root/("april30-"+role) for role in roles}
    cameras = {role:frames(path) for role,path in folders.items()}
    if (not all(audit[r]["complete"] for r in roles)
            or audit["first_different_action"]["decision"] != 24
            or any(sorted(v)!=list(range(1,597)) for v in cameras.values())):
        raise ValueError("Unexpected inputs or incomplete comparison")
    for role in roles:
        for tick in (8,12,24):
            if boxes[role][str(tick)]["camera"]!=cameras[role][tick]:
                raise ValueError("Actor report belongs to another camera")
    @lru_cache(maxsize=12)
    def picture(role,key):
        raw = (folders[role]/"pictures"/(key+".jpg")).read_bytes()
        if sha256(raw).hexdigest()!=key:
            raise ValueError("Modified photograph")
        return Image.open(BytesIO(raw)).convert("RGB")
    output.parent.mkdir(parents=True,exist_ok=True)
    enc = subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n","-f","rawvideo",
        "-pixel_format","rgb24","-video_size","1120x736","-framerate","20","-i","-",
        "-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",
        str(output)],stdin=subprocess.PIPE)
    title,label,body,small = font(34,True),font(22,True),font(21),font(16)
    ticks = [tick for tick in range(1,597) for _ in range({8:35,12:50,24:30,596:22}.get(tick,1))]
    try:
        for tick in ticks:
            im = Image.new("RGB",(1120,736),"#101b24")
            draw = ImageDraw.Draw(im)
            draw.text((34,22),"Which one moved when I pressed Space?",fill="white",font=title)
            draw.text((1084,33),f"{tick/20:.2f} s",anchor="ra",fill="#dce3e7",font=body)
            for i,role in enumerate(roles):
                x = (35,577)[i]
                color = ("#fda88f","#77e4bc")[i]
                draw.line((x,80,x+506,80),fill=color,width=3)
                draw.text((x,93),("Previous player","Checks the first flap")[i],fill=color,font=label)
                points = [r["score"] for r in audit[role]["changes"] if r["frame"]<=tick]
                if points:
                    draw.text((x+506,95),f"Gates   {points[-1]}",anchor="ra",fill="white",font=body)
                camera = picture(role,cameras[role][tick]).copy()
                if tick in (8,12):
                    rect = boxes[role][str(tick)]["actor_box_native"]
                    if rect:
                        ImageDraw.Draw(camera).rectangle(rect,outline=color,width=4)
                w,h = camera.size
                crop = camera.crop((w//2-210,20,w//2+210,h-52))
                crop.thumbnail((430,480),Image.Resampling.LANCZOS)
                im.paste(crop,(x+(506-crop.width)//2,138))
            note = ("Both players get the same opening and press Space." if tick<8 else
                    "Both players picked the white cloud. The boxes show their readings." if tick<12 else
                    "The bird rose in two pictures. The revised player picked it up." if tick<24 else
                    "At 1.20 seconds the revision queued a flap. The previous player skipped." if tick<60 else
                    "Every point above comes from the score drawn by the game.")
            draw.text((35,631),note,font=body,fill="white")
            footer = "Opening decision held for inspection" if tick in (8,12,24) else "Original organizer cameras  /  20 frames per second"
            draw.text((35,688),footer,fill="#aabec9",font=small)
            enc.stdin.write(im.tobytes())
    finally:
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Encoder failed")
    return dict(frames=len(ticks),fps=20,sha256=sha256(output.read_bytes()).hexdigest(),bytes=output.stat().st_size)


if __name__ == "__main__":
    print(json.dumps(film(*map(Path,sys.argv[1:])),indent=2))

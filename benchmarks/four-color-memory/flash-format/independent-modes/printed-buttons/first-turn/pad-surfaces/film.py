"""Render the two original Ubuntu cameras with the measured component outlines."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[2]))
from audit_camera import GOAL, controls_for, read, read_game
from compare import CASES, labels, registered_case

PAPER,INK,MUTED,RED,GREEN="#f7f3eb","#132c32","#4d6368","#a73e2e","#136452"
FONT=HERE.parents[6]/"site/fonts"


@lru_cache(maxsize=12)
def font(size,bold=False):
    return ImageFont.truetype(str(FONT/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=160)
def frame(path):
    assert sha256(path.read_bytes()).hexdigest()==path.stem
    with Image.open(path) as source:
        return ImageOps.contain(source,(560,364),Image.Resampling.LANCZOS)


def render(records, host, case, destination):
    mode=CASES[case][0]
    transcriptions=labels()
    builds=read(HERE/"builds.json")
    scores={role:registered_case(records/(case+"-"+role),mode,role,transcriptions,builds)
            for role in ("previous","trial")}
    pixels=read(HERE/"opening-pixels.json")[host]
    before,after=scores["previous"],scores["trial"]
    assert before["completed"]==0 and not before["actions"] and after["completed"]>=3
    assert before["seed"]==after["seed"] and before["opening"]==after["opening"]==pixels["trial"]["opening"]
    assert len(pixels["previous"]["centers"])==0 and len(pixels["trial"]["centers"])==4
    groups=[]
    for role in ("previous","trial"):
        folder=records/(case+"-"+role)
        pics,_,_=read_game(folder,GOAL,controls_for(mode))
        groups.append((folder/"pictures",dict(pics),pixels[role]))
    counts=read(HERE/"replay.json")["clipped"]
    assert [counts[r]["board_scans"] for r in ("previous","trial")]==[596,1]
    clipped=records/"clipped-trial"
    packets=read(clipped/"pictures.json")
    keys={k for p in packets for t,k in p["recent"]}
    assert keys=={counts["trial"]["opening"]}
    clipped_frame=frame(clipped/"pictures"/(keys.pop()+".jpg"))
    destination.parent.mkdir(exist_ok=True,parents=True)
    command=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1200x742","-r","24",
             "-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p",
             "-movflags","+faststart",str(destination)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i in range(23*24):
            sec=i/24
            canvas=Image.new("RGB",(1200,742),PAPER)
            d=ImageDraw.Draw(canvas)
            if sec<18:
                d.text((32,20),"Four pads. What was the fifth box?",fill=INK,font=font(46,True))
                d.text((34,86),f"Ubuntu  ·  same game, same seed, same request to start {mode.title()} Mode",fill=MUTED,font=font(23))
                t=max(1,min(596,1+int((sec-6)*595/8)))
                for j,(folder,photos,support) in enumerate(groups):
                    x=32+j*586
                    d.text((x,150),("Previous player","Revised player")[j],fill=INK,font=font(29,True))
                    photo=frame(folder/(photos[t]+".jpg"))
                    ox=x+(560-photo.width)//2
                    oy=202+(364-photo.height)//2
                    canvas.paste(photo,(ox,oy))
                    if sec<6:
                        sx,sy=photo.width/support["small_size"][0],photo.height/support["small_size"][1]
                        for shape in support["components"]:
                            l,top,r,b=shape["box"]
                            painted=shape["center_connected"]*2>shape["full_area"]
                            if painted or j==0:
                                d.rectangle((ox+l*sx,oy+top*sy,ox+r*sx,oy+b*sy),
                                            outline="#7bf3c1" if painted else "#ff904d",width=4)
                    caption=(("5 boxes. One is part of the title.","4 pads with painted centers.")[j]
                             if sec<6 else ("149 turns on the start menu.",f'{after["completed"]} rounds completed.')[j]
                             if sec>=14 else f"Game clock   {t/20:.1f} s of 30 s")
                    d.text((x,591),caption,font=font(25,True),fill=RED if not j else GREEN)
                d.line((32,653,1168,653),fill="#bcc7bf",width=2)
                foot=("The four pads fill almost all of their boxes. The letters fill about a quarter of theirs."
                      if sec<6 else "Original organizer camera frames. Playback sped up 3.7×." if sec<14
                      else "A round counts after the camera shows the flashes, the clicks and the following level.")
                d.text((34,677),foot,font=font(23),fill=MUTED)
            else:
                d.text((32,20),"What if the board stays incomplete?",fill=INK,font=font(46,True))
                d.text((34,86),"Separate clipped game  ·  596 identical camera pictures  ·  149 decisions",fill=MUTED,font=font(24))
                canvas.paste(clipped_frame,(34,184))
                for j,role in enumerate(("previous","trial")):
                    y=213+j*175
                    row=counts[role]
                    d.text((645,y),("Previous player","Revised player")[j],fill=MUTED,font=font(25))
                    n=row["board_scans"]
                    d.text((645,y+40),f"{n} board scan"+("s" if n!=1 else ""),fill=RED if not j else GREEN,font=font(43,True))
                d.line((32,624,1168,624),fill="#bcc7bf",width=2)
                d.text((34,661),"Both players withheld every click. Counts come from replaying the original packets.",font=font(23),fill=INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("destination",type=Path)
    cli.add_argument("--host",choices=("mac","ubuntu"),default="ubuntu")
    cli.add_argument("--case",choices=("november-easy","november-hard"),default="november-easy")
    a=cli.parse_args()
    render(a.records,a.host,a.case,a.destination)

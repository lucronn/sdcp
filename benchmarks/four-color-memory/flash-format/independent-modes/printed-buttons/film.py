"""Show the same Ubuntu opening and the Mac game where only one reader started."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps
from measure_buttons import HERE, read
from audit_camera import GOAL, controls_for, read_game

PAPER,INK,GREEN,GRAY = "#f6f3ec","#173239","#166450","#536b69"


@lru_cache
def font(size,bold=False):
    return ImageFont.truetype(str(HERE.parents[4]/"site/fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=128)
def photo(path):
    assert sha256(path.read_bytes()).hexdigest()==path.stem
    with Image.open(path) as im:
        return ImageOps.pad(im,(548,365),Image.Resampling.LANCZOS,color=PAPER)


def render(previous,current,mac,destination):
    old_folder=previous/"wide-hard-trial"
    new_folder=current/"repair-hard-trial"
    old=read(HERE.parent/"results-ubuntu.json")["cases"]["wide-hard"]["trial"]
    new=read(HERE/"results-ubuntu.json")["cases"]["repair-hard"]["trial"]
    assert old["opening"]==new["opening"] and old["seed"]==new["seed"]
    opening=new_folder/"pictures"/(new["opening"]+".jpg")
    optical=read(HERE/"optics.json")["ubuntu-wide-hard"]
    assert optical["opening"]==opening.stem
    parts=[p for p in optical["trial"][0]["panels"] if p["text"]]
    assert {p["text"] for p in parts}=={"easy mode","hard mode"}
    with Image.open(opening) as im:
        snippets=[im.crop(p["box"]) for p in parts]
        for index,snippet in enumerate(snippets):
            scale=min(278/snippet.width,68/snippet.height)
            snippets[index]=snippet.resize((round(snippet.width*scale),round(snippet.height*scale)),Image.Resampling.NEAREST)
    feeds=[]
    original={round(t*20):key for p in read(old_folder/"pictures.json") for t,key in p["recent"]}
    assert sorted(set(range(1,597))-set(original))==old["missing_frames"]==[5,6,7,8]
    feeds.append((original,old_folder/"pictures"))
    feeds.append((dict(read_game(new_folder,GOAL,controls_for("wide-hard"))[0]),new_folder/"pictures"))
    first_ms=read(HERE.parent/"opening-check.json")["Ubuntu"]["wide-hard"]["first_native_relay_ms"]
    new_ms=new["first_reply"]["relay_ms"]
    mac_pair=read(HERE/"results-mac.json")["cases"]["october-easy"]
    before,after=mac_pair["previous"],mac_pair["trial"]
    assert before["opening"]==after["opening"] and before["seed"]==after["seed"]
    assert before["completed"]==0 and not before["actions"] and after["completed"]==6
    mac_feeds=[]
    for role in ("previous","trial"):
        folder=mac/("october-easy-"+role)
        mac_feeds.append((dict(read_game(folder,GOAL,controls_for("easy"))[0]),folder/"pictures"))
    destination.parent.mkdir(exist_ok=True,parents=True)
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1200x712",
         "-r","24","-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","18",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for i in range(28*24):
            elapsed=i/24
            canvas=Image.new("RGB",(1200,712),PAPER)
            d=ImageDraw.Draw(canvas)
            d.text((30,18),"Can the player read the start button?",font=font(44,True),fill=INK)
            mac_game=elapsed>=18
            subtitle="Mac · same game, same menu, same request to start Easy Mode" if mac_game else "Ubuntu · same game, same menu, same request to start Hard Mode"
            d.text((32,82),subtitle,font=font(23),fill=GRAY)
            d.text((32,134),"Previous menu reader",font=font(25,True),fill=INK)
            d.text((619,134),"Revised menu reader",font=font(25,True),fill=INK)
            inspecting=2<=elapsed<6
            gap=6<=elapsed<9
            final=elapsed>=16
            if mac_game:
                frame=max(1,min(596,1+int((elapsed-19)*595/6)))
            elif elapsed<6:
                frame=1
            elif gap:
                frame=8
            elif final:
                frame=596
            else:
                frame=min(596,9+int((elapsed-9)*587/7))
            for j,(frames,folder) in enumerate(mac_feeds if mac_game else feeds):
                x=(32,619)[j]
                if j==1 and inspecting:
                    for k,(part,snippet) in enumerate(zip(parts,snippets)):
                        y=210+k*132
                        canvas.paste(snippet,(x+12,y))
                        d.text((x+311,y+18),part["text"],font=font(24,True),fill=GREEN)
                    d.text((x+12,512),"Native pixels beside their transcription",font=font(18),fill=GRAY)
                elif frame in frames:
                    canvas.paste(photo(folder/(frames[frame]+".jpg")),(x,182))
                else:
                    d.rectangle((x,182,x+548,547),fill="#e5eae5")
                    d.text((x+28,308),"No camera update",font=font(32,True),fill=INK)
                    d.text((x+28,372),"Missing frames 5 through 8",font=font(24),fill=GRAY)
            if mac_game:
                if elapsed<19:
                    caption="On this Mac opening, reading the button changes who gets to play."
                elif elapsed<25:
                    caption=f"Mac game clock   {frame/20:.2f} s of 30 s     ·     Playback sped up 5×"
                else:
                    caption="The previous player stayed on the menu. The revised player cleared six rounds."
            elif elapsed<2:
                caption="Both players see the same opening. Each must click Hard Mode."
            elif inspecting:
                caption="The old reader searched two resized screens. The new one reads the buttons at full size."
            elif gap:
                caption="At frame 8 the revised player has the next picture and its click acknowledgment."
            elif final:
                caption="Both show Level 8. The revised recording kept all 596 frames for scoring."
            else:
                caption=f"Game clock   {frame/20:.2f} s of 30 s     ·     Playback sped up 4.2×"
            d.line((32,573,1168,573),fill="#afc1b8")
            d.text((32,599),caption,font=font(25,True),fill=INK)
            left=f"First click   {first_ms:.0f} ms   ·   Next turn at frame 12"
            right=f"First click   {new_ms:.0f} ms   ·   Next turn at frame 8"
            if mac_game:
                left=f'First reply   {before["first_reply"]["relay_ms"]:.0f} ms   ·   Skip'
                right=f'First reply   {after["first_reply"]["relay_ms"]:.0f} ms   ·   Correct click'
            d.text((32,663),left,font=font(21),fill=GRAY)
            d.text((619,663),right,font=font(21),fill=GREEN)
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Video encoder failed.")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("previous","current","mac","destination"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    render(args.previous,args.current,args.mac,args.destination)

"""Render all delivered camera frames at their native clock with accepted pad clicks."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageOps

from film import font, PAPER, INK, MUTED, GREEN
from compare import CASES, HERE, read
from audit_camera import GOAL, controls_for, read_game

PAD_COLORS={"red":"#bb3a33","green":"#187653","blue":"#2453ad","yellow":"#ebce4b"}


def render(records,destination,case):
    trial=read(HERE/"results-endurance.json")["cases"][case]["trial"]
    assert trial["completed"] is not None
    folder=records/(case+"-trial")
    mode=CASES[case][0]
    frames,_,_=read_game(folder,GOAL,controls_for(mode),seconds=120)
    rounds=trial["rounds"]
    @lru_cache(maxsize=128)
    def picture(key):
        path=folder/"pictures"/(key+".jpg")
        assert sha256(path.read_bytes()).hexdigest()==key
        with Image.open(path) as source:
            return ImageOps.contain(source,(608,395),Image.Resampling.LANCZOS)

    def swatches(draw, sequence, y):
        if not sequence:
            draw.text((690,y),"—",font=font(21),fill=MUTED)
        for i,color in enumerate(sequence):
            x=690+(i%8)*35
            top=y+(i//8)*36
            draw.rounded_rectangle((x,top,x+30,top+30),radius=5,fill=PAD_COLORS[color])
            draw.text((x+8,top+3),color[0].upper(),font=font(17,True),
                      fill=INK if color=="yellow" else "white")

    @lru_cache(maxsize=24)
    def compose(key,level,shown,accepted,clock):
        im=Image.new("RGB",(1000,592),PAPER)
        draw=ImageDraw.Draw(im)
        draw.text((28,15),"How long a pattern can the player repeat?",fill=INK,font=font(37,True))
        draw.text((30,70),f"Ubuntu  ·  {mode.title()} Mode  ·  original game clock   {clock//60}:{clock%60:02d}",fill=MUTED,font=font(21))
        photo=picture(key)
        im.paste(photo,(28+(608-photo.width)//2,121+(395-photo.height)//2))
        draw.text((688,133),f"Level {level}" if level else "Start menu",fill=INK,font=font(26,True))
        draw.text((688,201),"Flashes seen",fill=MUTED,font=font(19))
        swatches(draw,shown,232)
        draw.text((688,351),"Clicks accepted",fill=MUTED,font=font(19))
        swatches(draw,accepted,382)
        draw.line((28,523,974,523),fill="#b4c4bc")
        draw.text((30,546),"The sidebar follows the recorded flashes and the game’s acknowledged clicks.",font=font(21),fill=GREEN)
        return im.tobytes()

    destination.parent.mkdir(exist_ok=True,parents=True)
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-s","1000x592","-pix_fmt","rgb24","-r","20",
         "-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for tick,key in frames:
            current=next((r for r in rounds if r["first"]<=tick<=r["last"]),None)
            shown=tuple(color for cue in current["cues"] if cue["first"]<=tick for color in cue["pads"]) if current else ()
            accepted=tuple(a["target"] for a in current["answers"] if a["applied"]<=tick) if current else ()
            encoder.stdin.write(compose(key,current["level"] if current else 0,shown,accepted,tick//20))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Failed to encode original camera replay")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("destination",type=Path)
    cli.add_argument("--case",choices=("november-easy","november-hard"),default="november-hard")
    args=cli.parse_args()
    render(args.records,args.destination,args.case)

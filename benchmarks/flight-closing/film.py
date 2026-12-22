"""Play the original final flight seconds, then enlarge the last four photographed balances."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1]/"site/fonts"
WHITE, MUTED, MONEY, BG = "#f0f5f8", "#b6c7d2", "#a4e2c0", "#101d28"
SIZE = (1440, 744)


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def footage(seconds, key, pictures, *, paused=False, number=0):
    canvas = Image.new("RGB",SIZE,BG)
    pen = ImageDraw.Draw(canvas)
    pen.text((32,17), "The $40 between decisions", font=font(47,True), fill=WHITE)
    heading = ("The four pictures from the final decision." if paused else
               "The game sent four pictures for every decision. Here are the last four seconds.")
    pen.text((34,85),heading,font=font(24),fill=MUTED)
    with Image.open(pictures/(key+".jpg")) as game:
        canvas.paste(game.resize((874,546), Image.Resampling.LANCZOS),(32,150))
        panel = game.crop((570,7,713,47)).resize((429,120),Image.Resampling.NEAREST)
    pen.text((950,180),"Game display",font=font(31,True),fill=WHITE)
    canvas.paste(panel,(950,246))
    pen.text((950,425),f"{seconds:.2f} seconds",font=font(34,True),fill=MONEY)
    if paused:
        message = "Decision picture" if number==4 else "Between decisions"
        pen.text((950,493),message,font=font(26),fill=WHITE)
        pen.text((950,570),f"Picture {number} of 4",font=font(23),fill=MUTED)
    else:
        pen.text((950,493),"Playing at game speed",font=font(25),fill=MUTED)
    return canvas.tobytes()


def render(evidence,output):
    report=json.loads((HERE/"results.json").read_bytes())
    folder=evidence/"repeat"
    packets=json.loads((folder/"pictures.json").read_bytes())
    pictures=evidence/"pictures"
    frames=[item for packet in packets for item in packet["recent"]]
    assert len(frames)==1196 and frames[-1][0]==59.8
    args=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1440x744",
          "-r","20","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p",
          "-movflags","+faststart",str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as pipe:
        for t,key in frames[-84:]:
            pipe.stdin.write(footage(t,key,pictures))
        for i,(t,key) in enumerate(frames[-4:],1):
            view=footage(t,key,pictures,paused=True,number=i)
            for _ in range(36):
                pipe.stdin.write(view)
        card=Image.new("RGB",SIZE,BG)
        pen=ImageDraw.Draw(card)
        pen.text((56,36),"What the practice scorer could confirm",font=font(48,True),fill=WHITE)
        pen.text((58,110),"The repeat matched the original flight on 299 controls and 1,196 game pictures.",
                 font=font(25),fill=MUTED)
        for x,title in [(990,"Before"),(1370,"After")]:
            pen.text((x,207),title,anchor="ra",font=font(28),fill=MUTED)
        for i,(label,name) in enumerate([("Original course","repeat"),("Fresh course A","A"),("Fresh course B","B")]):
            row=report["flights"]["live/"+name]
            y=285+95*i
            pen.text((58,y),label,font=font(36,True),fill=WHITE)
            for x,field,color in [(990,"prior",WHITE),(1370,"revised",MONEY)]:
                pen.text((x,y),f"${row[field]:,}",anchor="ra",font=font(39,True),fill=color)
        pen.text((58,635),"Local practice dollars from the game display. The organizer saved zero in each run.",
                 font=font(24),fill=MUTED)
        final=card.tobytes()
        for _ in range(100):
            pipe.stdin.write(final)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("FFmpeg failed to encode the final pictures")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    render(args.evidence,args.output)

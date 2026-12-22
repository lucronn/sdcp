"""Render the measured April turn and route alongside the organizer's original camera."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def font(size):
    return ImageFont.truetype(str(HERE.parents[1]/"site/fonts/dm-sans.ttf"),size)


def still(root,digest,size):
    data=(root/"pictures"/(digest+".jpg")).read_bytes()
    assert sha256(data).hexdigest()==digest
    with Image.open(BytesIO(data)) as image:
        return image.crop((200,80,800,680)).resize((size,size),Image.Resampling.LANCZOS)


def render(game,route,effect,out):
    packets=json.loads((game/"pictures.json").read_bytes())
    frames={round(sec*20):key for row in packets for sec,key in row["recent"]}
    rotation=effect["rotation"]
    assert rotation["confirmed"] and route["measured_quarter_turn_frames"]==rotation["quarter_turn_hold_frames"]
    assert route["notebook"]==effect["notebook"]==json.loads((game/"practice.json").read_bytes())["notebook_sha256"]
    original=still(game,frames[round(20*rotation["first_view_seconds"])],145)
    gold,blue,white,muted="#ffd36d","#77c3e4","#f3f6f3","#b7c7ca"
    big,medium,small=font(31),font(21),font(17)
    clips=[range(4,125),range(181,277),range(490,630),range(649,671)]
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-s","1080x650","-pix_fmt","rgb24",
                           "-r","20","-i","-","-an","-c:v","libx264","-crf","21","-pix_fmt","yuv420p",
                           "-movflags","+faststart",out],stdin=subprocess.PIPE) as ff:
        for clip in clips:
            for tick in clip:
                sec=tick/20
                page=Image.new("RGB",(1080,650),"#142126")
                draw=ImageDraw.Draw(page)
                draw.text((25,14),"Finding a route from the maze camera",font=big,fill=white)
                draw.text((25,67),"Original game",font=medium,fill=muted)
                if tick in frames:
                    page.paste(still(game,frames[tick],492),(25,109))
                else:
                    draw.text((45,340),"No delivered frame",font=medium,fill=white)
                if sec<6.5:
                    draw.text((560,67),"Measuring a turn",font=medium,fill=gold)
                    page.paste(original,(560,147))
                    draw.text((560,300),"Opening view",font=small,fill=muted)
                    if sec>=rotation["returning_view_seconds"]:
                        returned=round(20*rotation["returning_view_seconds"])
                        page.paste(still(game,frames[returned],145),(753,147))
                        draw.text((753,300),f"After {rotation['degrees_360_hold_frames']} held frames",font=small,fill=muted)
                        draw.text((560,380),"The same walls come back into view.",font=medium,fill=white)
                    else:
                        draw.text((560,380),"Looking for the same walls again.",font=medium,fill=white)
                else:
                    draw.text((560,67),"Player’s estimated route",font=medium,fill=gold)
                    positions=[(0,0)]+[tuple(a["local_position"]) for a in route["positions"] if a["seconds"]<=sec]
                    xy=[(635+68*x,393-68*y) for x,y in positions]
                    if len(xy)>1:
                        draw.line(xy,fill=blue,width=6)
                    for x,y in xy:
                        draw.ellipse((x-5,y-5,x+5,y+5),fill=blue)
                    x,y=xy[-1]
                    draw.ellipse((x-9,y-9,x+9,y+9),fill=gold)
                    draw.text((612,413),"Start",font=small,fill=muted)
                    draw.text((560,482),f"{route['measured_quarter_turn_frames']} held frames per quarter turn",font=medium,fill=white)
                    draw.text((560,527),f"{len(positions)-1} forward steps accepted by the player",font=small,fill=muted)
                draw.text((25,613),f"Game clock  {sec:05.2f} s",font=small,fill=white)
                ff.stdin.write(page.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Maze replay encoding failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("game","route","effect","output"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    render(args.game,json.loads(args.route.read_bytes()),json.loads(args.effect.read_bytes()),args.output)

"""Render the original approach and visible finish at the organizer's 20 frames per second."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo

HERE=Path(__file__).resolve().parent


def render(game, score, card, output, course):
    assert card["verified_finish"]
    green=round(score["first_green"]["seconds"]*20)
    finish=round(card["first_of_three_result_frames"]["seconds"]*20)
    _,_,_,frames=journal(game)
    title,label,smaller=[ImageFont.truetype(str(HERE.parents[1]/"site/fonts/dm-sans.ttf"),size) for size in (34,24,19)]
    begin=max(min(frames),green-65)
    end=min(max(frames),finish+65)
    with subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x700","-r","20",
                           "-i","-","-an","-c:v","libx264","-crf","18","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",
                           output],stdin=subprocess.PIPE) as enc:
        for tick in range(begin,end+1):
            page=Image.new("RGB",(1080,700),"#142226");draw=ImageDraw.Draw(page)
            draw.text((26,17),f"Finding the exit in the {course} maze",font=title,fill="white")
            if tick in frames:
                with photo(game,frames[tick]) as source:
                    page.paste(source.crop((200,80,800,680)),(26,77))
            else:draw.text((75,365),"No picture delivered",font=smaller,fill="white")
            draw.text((667,146),"Organizer clock",font=smaller,fill="#a4c2bf")
            draw.text((667,179),f"{tick/20:.2f} s",font=title,fill="white")
            if tick>=green:
                draw.text((667,284),"First sight of the exit",font=label,fill="#b5efd6")
                draw.text((667,324),f"{green/20:g} s",font=smaller,fill="white")
            if tick>=finish:
                draw.text((667,413),"Game time at finish",font=smaller,fill="#a4c2bf")
                shown=card["printed_time"].rsplit(":",1)
                draw.text((667,452),".".join(shown),font=title,fill="#b5efd6")
            enc.stdin.write(page.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError("ffmpeg failed")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("game","score","card","output"):p.add_argument(name,type=Path)
    p.add_argument("course")
    a=p.parse_args();render(a.game,json.loads(a.score.read_bytes()),json.loads(a.card.read_bytes()),a.output,a.course)

"""Render a synchronized comparison using the images delivered by the maze organizer."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import json
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from distant_step import journal
from survey_review import photo, command


def render(old, new, measurement, output):
    data = json.loads(measurement.read_bytes())
    games = old, new
    journals = [journal(game) for game in games]
    camera = [j[3] for j in journals]
    moves = [{t["frame"]: command(t) for t in j[1] if command(t)} for j in journals]
    pulse = next(p for p in data["side_pulses"] if not p["second_pulse"])
    first = pulse["start_frame"]
    if not data["same_opening"] or camera[0].get(first) != camera[1].get(first):
        raise ValueError("Comparison requires the same original decision image at the side look")
    name = {"k":"May", "b":"February", "m":"July"}[new.name]
    font_path = HERE.parents[2] / "site/fonts/dm-sans.ttf"
    title, label, body, small = [ImageFont.truetype(str(font_path), n) for n in (36, 26, 21, 17)]
    ink, muted, bg, accent = "#f3f3ed", "#bfd0cd", "#132428", "#f3ce80"
    names = {"ArrowLeft":"turn left", "ArrowRight":"turn right", "w":"walk forward", "a":"step left", "d":"step right"}
    observed = ("left" if pulse["key"] == "a" else "right")
    @lru_cache(maxsize=8)
    def view(i, tick):
        with photo(games[i], camera[i][tick]) as image:
            return image.crop((200,80,800,680))
    def panel(i, tick, draw, page, held):
        x = (30, 668)[i]
        draw.text((x,99), ("Released player", "Side-step trial")[i], font=label, fill=ink)
        if tick not in camera[i]:
            draw.text((x+55,325), "No camera picture delivered", font=body, fill=muted)
            return
        orig = view(i, tick)
        page.paste(orig.resize((480,480), Image.Resampling.LANCZOS), (x+55,141))
        if held:
            floor = np.asarray(orig.crop((0,300,600,600)),dtype=np.int16)
            mask = np.all(abs(floor[1:]-220)<=17,axis=2)
            heights = np.where(mask.any(axis=0),1+mask.argmax(axis=0),300)
            open_floor = heights < 300/1.4
            edges = np.flatnonzero(np.diff(open_floor,prepend=False,append=False))
            y = 622
            draw.rectangle((x+55,y,x+535,y+8),fill="#4b6264")
            for left,right in zip(edges[::2],edges[1::2]):
                draw.rectangle((x+55+round(left*.8),y,x+54+round(right*.8),y+8),fill=accent)
            draw.line((x+295,y-5,x+295,y+13),fill="white",width=2)
        previous = max((t for t in moves[i] if t<=tick),default=None)
        if previous is not None:
            key, duration = moves[i][previous]
            draw.text((x+55,648), f"{previous/20:.1f} s   {names.get(key,key)}   ·   {duration} frames", font=body, fill=accent)
    first_tick=max(first-26,1)
    last=min(first+130,max(camera[0]),max(camera[1]))
    timeline = [(tick,False,False) for tick in range(first_tick,first)]
    timeline += [(first,True,False)]*42
    timeline += [(tick,False,False) for tick in range(first,last+1)]
    card = data["trial"]["card"]
    arrival_tick = None
    if card["verified_finish"]:
        arrival_tick = round(card["first_of_three_result_frames"]["seconds"] * 20)
        timeline += [(tick,False,False) for tick in range(arrival_tick-64, arrival_tick+12)]
    timeline += [(last,False,True)]*62
    args=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
          "-r","20","-i","-","-an","-c:v","libx264","-threads","2","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for tick,held,outcome in timeline:
            page=Image.new("RGB",(1280,720),bg)
            draw=ImageDraw.Draw(page)
            draw.text((30,19),f"Where the {name} maze looks closed",font=title,fill=ink)
            if outcome:
                draw.text((30,76),"At the end of the ten-minute game",font=label,fill=muted)
                for i,r in enumerate((data["baseline"],data["trial"])):
                    x=(30,668)[i]
                    when=r["card"]["first_of_three_result_frames"]
                    at=round(20*when["seconds"]) if when else max(camera[i])
                    page.paste(view(i,at).resize((440,440),Image.Resampling.LANCZOS),(x+55,147))
                    printed=r["card"].get("printed_time") if r["card"]["verified_finish"] else None
                    result=("Finished in "+".".join(printed.rsplit(":",1))) if printed else "Timed out"
                    draw.text((x+55,610),("Released player","Side-step trial")[i],font=body,fill=muted)
                    draw.text((x+55,642),result,font=label,fill=accent)
            else:
                caption=(f"Same picture at {tick/20:.1f} s. The bar marks visible floor on the {observed}." if held
                         else f"Original cameras   ·   {tick/20:.2f} game seconds")
                if arrival_tick is not None and tick >= arrival_tick-64:
                    caption=f"Approaching the exit   ·   {tick/20:.2f} game seconds"
                elif not held and pulse.get("cleared") and pulse["end_frame"] <= tick < pulse["end_frame"]+45:
                    caption=f"The step exposed the center. The floor edge moved {pulse['advance_px']} pixels."
                draw.text((30,65),caption,font=body,fill=muted)
                for i in (0,1): panel(i,tick,draw,page,held)
            proc.stdin.write(page.tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError("Video encoding failed")
    return len(timeline)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("old","new","measurement","output"):
        cli.add_argument(name,type=Path)
    a=cli.parse_args()
    print(render(a.old,a.new,a.measurement,a.output),"frames")

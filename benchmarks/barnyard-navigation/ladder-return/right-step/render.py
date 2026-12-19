"""Make the annotated replay from consecutive public viewer frames at their recorded times."""
from bisect import bisect_right
from io import BytesIO
import math
import subprocess

from PIL import Image, ImageDraw, ImageFont

from verify import HERE, check, spectator

WHITE = "#f5f5ee"
MUTED = "#b6c3bb"
GREEN = "#88e8ac"
FONTS = {n:ImageFont.load_default(size=n) for n in (17, 19, 23, 32, 43)}


def compose(game, row, seconds, index, rest, jumped):
    image = Image.new("RGB",(1280,720),"#15201e")
    d = ImageDraw.Draw(image)
    def label(x,y,value,n,color=WHITE):
        d.text((x,y),value,font=FONTS[n],fill=color)
    label(24,20,"Magadeath",43)
    label(25,76,"SDCP playing Barnyard Brimstone on the VM",23,MUTED)
    label(1010,37,"Spectator replay",23)
    area = game.resize((944,531),Image.Resampling.LANCZOS)
    image.paste(area,(24,122))
    sidebar = 993
    label(24,670,"Public game view",19,MUTED)
    label(852,670,f"{seconds:.1f} s",19,MUTED)
    if row["rails"] is None:
        label(sidebar,151,"Entering the arena",23)
        return image
    vertical = index >= jumped
    if vertical:
        box = (472,348,611,435)
        ref = (rest["stripe"] + 188 - box[1])*2
        delta = row["stripe"]-rest["stripe"]
        heading = "Crate stripe"
        value = f"{delta} px down" if delta else "At start"
        action = "One Space press"
    else:
        box = (442,281,528,387)
        ref = (rest["rails"][0] + 390 - box[0])*2
        delta = row["rails"][0]-rest["rails"][0]
        heading = "Ladder rail"
        value = f"{abs(delta)} px {'left' if delta < 0 else 'right'}" if delta else "At start"
        action = "Step right, then left"
    # The small ticks mark the original position without covering the measured edge.
    x,y = sidebar,208
    big = game.crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2),Image.Resampling.NEAREST)
    image.paste(big,(x,y))
    if vertical:
        for edge in (x,x+big.width-11):
            d.line((edge,y+ref,edge+10,y+ref),fill=GREEN,width=3)
    else:
        for edge in (y,y+big.height-11):
            d.line((x+ref,edge,x+ref,edge+10),fill=GREEN,width=3)
    scale = 944/1280
    rectangle=(24+round(box[0]*scale),122+round(box[1]*scale),24+round(box[2]*scale),122+round(box[3]*scale))
    d.rectangle(rectangle,outline=GREEN,width=2)
    label(sidebar,150,heading,32)
    label(sidebar,461,value,43,GREEN)
    label(sidebar,531,"from the starting mark",19,MUTED)
    label(sidebar,608,action,19)
    return image


def render():
    proof = check()
    rows, sources = spectator()
    marks = proof["public_viewer"]["observed_indices"]
    rest = rows[marks["initial"]]
    jumped = next(i for i in range(marks["returned"]+1,len(rows)) if rows[i]["stripe"] != rest["stripe"])
    first, end = marks["initial"]-10, marks["landed"]+10
    times = [r["ns"] for r in rows]
    fps = 15
    count = math.ceil((times[end]-times[first])*fps/1e9)
    proc = subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo",
                             "-pix_fmt","rgb24","-s","1280x720","-r",str(fps),"-i","-","-an",
                             "-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p",
                             "-movflags","+faststart",str(HERE/"replay.mp4")],stdin=subprocess.PIPE)
    try:
        for n in range(count):
            seconds = n/fps
            idx = bisect_right(times,times[first]+int(seconds*1e9))-1
            row = rows[idx]
            with Image.open(BytesIO(sources[row["picture"]])) as src:
                frame = compose(src.convert("RGB"),row,seconds,idx,rest,jumped)
            proc.stdin.write(frame.tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError("FFmpeg could not finish the replay")
    print(f"{count} video frames at {fps} fps, spectator frames {first} through {end-1}")


if __name__ == "__main__":
    render()

"""Draw the verified July opening and the measured Mac CPU comparison."""
from io import BytesIO
from pathlib import Path
import json

from PIL import Image, ImageDraw, ImageFont

from replay import HERE, load_tape

report=json.loads((HERE/"mac-result.json").read_bytes())
games,pictures=load_tape()
canvas=Image.new("RGB",(940,625),"#f4f1e9")
draw=ImageDraw.Draw(canvas)
font=lambda size: ImageFont.load_default(size=size)
ink="#1b2525"
draw.text((24,17),"Reading the maze before its first move",font=font(28),fill=ink)
draw.text((24,54),"Original July game pictures",font=font(16),fill=ink)
for left,frame,label in ((24,12,"Frame 12   /   the title is still clearing"),(480,64,"Frame 64   /   the first playable arrow")):
    row=next(r for r in games["july"]["turns"] if r["frame"]==frame)
    with Image.open(BytesIO(pictures[row["image_sha256"]])) as im:
        thumb=im.resize((432,270),Image.Resampling.LANCZOS)
        canvas.paste(thumb,(left,84))
        draw.rectangle((left,84,left+431,94),outline="#ffc94b",width=2)
    draw.text((left,365),label,font=font(18),fill=ink)
draw.line((24,400,912,400),fill="#b1b5ac")
draw.text((24,415),"CPU time through the first arrow",font=font(22),fill=ink)
draw.text((24,446),"Mac   /   median of five paired replays",font=font(16),fill=ink)
for y,name in ((483,"july"),(551,"september")):
    m=report["results"][name]["median_thread_cpu_ms"]["through_first_arrow"]
    draw.text((24,y+8),name.title(),font=font(18),fill=ink)
    for off,key,title,color in ((0,"parent","Selected","#5a6c79"),(25,"candidate","Trial","#146956")):
        draw.text((142,y+off),title,font=font(16),fill=ink)
        end=238+round(3.2*m[key])
        draw.rectangle((238,y+off+2,end,y+off+17), fill=color)
        draw.text((end+9,y+off),f"{m[key]:.1f} ms",font=font(16),fill=ink)
canvas.save(HERE/"opening.png")

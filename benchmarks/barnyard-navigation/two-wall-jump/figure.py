"""Render the measured jump at the timestamps at which the VM supplied each crop."""
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image, ImageDraw, ImageFont

from check import read

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / "results.json").read_text())["jump-one"]["frames"]
green, blue = "#84efac", "#88c9ff"
images = []
with tarfile.open(HERE / "originals.tar.gz") as archive:
    for row in rows:
        im = Image.new("RGB", (512, 576), "#181b21")
        draw = ImageDraw.Draw(im)
        draw.text((10, 8), "Magadeath    /    One Space press", font=ImageFont.load_default(size=22), fill="white")
        draw.text((10, 39), f"{row['seconds']:+.2f} s    Near wall {row['near']-rows[0]['near']:+} px    Far wall {row['far']-rows[0]['far']:+} px", font=ImageFont.load_default(size=18), fill="white")
        with Image.open(BytesIO(read(archive,row["file"]))) as raw:
            im.paste(raw.resize((496,480),Image.Resampling.NEAREST),(8,70))
        for x,k,color in ((8,"near",green),(114,"far",blue)):
            x = 8 + 2*x
            y = 70 + 2*row[k]
            y0 = 70 + 2*rows[0][k]
            draw.line((x,y0,x+30,y0), fill="white",width=2)
            draw.line((x+2,y,x+28,y), fill=color,width=3)
        draw.text((10, 552), "White marks show the two starting heights.",font=ImageFont.load_default(size=16),fill="#d6d9df")
        images.append(im)
durations = [max(20, round(1000*(b["seconds"]-a["seconds"]))) for a,b in zip(rows,rows[1:])]
images[0].save(HERE / "jump.gif", save_all=True, append_images=images[1:], duration=durations+[900], loop=0, disposal=2)

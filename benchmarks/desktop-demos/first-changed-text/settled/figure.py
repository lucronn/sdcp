"""Show the two originally recorded pictures used for one corrected GUI reading."""
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[3]/"site/fonts"


def text(draw,x,y,content,size,bold=False):
    face=ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)
    draw.text((x,y),content,font=face,fill="#20352a",anchor="lt")


def main():
    cases=json.loads((HERE/"measurements.json").read_bytes())["cases"]
    row=next(c for c in cases if c["first_text"]=="tulip|" and c["edge_text"]=="tuli")
    canvas=Image.new("RGB",(1100,390),"#f7f6f0")
    draw=ImageDraw.Draw(canvas)
    text(draw,34,29,"Backspace came before the new letters",44,True)
    text(draw,36,95,"Two successive pictures from Mousepad on the same physical keypress.",24)
    with ZipFile(HERE/"camera.zip") as archive:
        for i,(frame,key,title) in enumerate(((row["first"],"first_text","First change"),(row["edge"],"edge_text","Line ending changed"))):
            x=36+532*i
            text(draw,x,151,title,28,True)
            src=Image.open(BytesIO(archive.read(frame[2]+".png"))).convert("RGB")
            view=src.crop((0,103,88,147)).resize((264,132),Image.Resampling.NEAREST)
            canvas.paste(view,(x,192))
            text(draw,x,348,"Reader returned  "+row[key],25)
            text(draw,x+273,251,f'+{(frame[1]-row["key_ns"])/1e6:.1f} ms',21)
    canvas.save(HERE/"deletion.png")


if __name__=="__main__":main()

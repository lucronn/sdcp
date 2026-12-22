"""Show each distinct center counter in the retained games for human transcription."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from verify import COUNTER


def sheet(root, output):
    examples={}
    for path in sorted(root.rglob("pictures/*.jpg")):
        with Image.open(path) as original:
            crop=original.convert("RGB").crop(COUNTER)
        key=sha256(crop.tobytes()).hexdigest()
        examples.setdefault(key,(crop,path.parent.parent.name))
    font=ImageFont.truetype(str(HERE.parents[2]/"site/fonts/dm-sans.ttf"),16)
    page=Image.new("RGB",(420,85*len(examples)),"white")
    draw=ImageDraw.Draw(page)
    for i,(key,(crop,case)) in enumerate(sorted(examples.items())):
        y=i*85
        page.paste(crop.resize((78,77),Image.Resampling.NEAREST),(4,y+3))
        draw.text((92,y+3),case,font=font,fill="black")
        draw.text((92,y+29),key[:32],font=font,fill="black")
        draw.text((92,y+51),key[32:],font=font,fill="black")
        print(key,case)
    page.save(output)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    sheet(a.root,a.output)

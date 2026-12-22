"""Put the last delivered camera picture from each longer race on a single scorecard."""
from argparse import ArgumentParser
from pathlib import Path
import json

from PIL import Image,ImageDraw
from film import label,INK,MUTED,GREEN,PAPER


def finishes(races, result, target):
    out=Image.new('RGB',(1120,913),PAPER)
    draw=ImageDraw.Draw(out)
    label(draw,40,30,'At the end of two minutes',42,bold=True)
    label(draw,42,87,'Last delivered game pictures, 119.8 seconds into the race.',23,MUTED)
    for i,(road,title) in enumerate([('long-a','A · refill course'),('long-e','E · fresh course')]):
        for j,(role,name) in enumerate([('release','Released'),('trial','Return after refill')]):
            score=result['roads'][road][role]['final']
            x=42+j*545
            y=149+i*373
            label(draw,x,y,f'{title}   /   {name}',24,INK,True)
            with Image.open(races/(road+'-'+role)/'last-hud.jpg') as src:
                field=src.convert('RGB').crop((64,64,576,576))
            panel=field.resize((289,289),Image.Resampling.LANCZOS)
            out.paste(panel,(x,y+46))
            label(draw,x+309,y+68,str(score),46,GREEN,True)
            label(draw,x+310,y+133,'points',22,MUTED)
            count=result['roads'][road][role]['game_overs']
            label(draw,x+310,y+221,str(count),35,INK,True)
            label(draw,x+310,y+270,'game overs',20,MUTED)
    out.save(target,quality=93,optimize=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for name in ('races','results','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    finishes(a.races,json.loads(a.results.read_bytes()),a.output)

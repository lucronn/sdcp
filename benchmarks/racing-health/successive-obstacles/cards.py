"""Catalog the printed score line on actual result cards for independent transcription."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont



def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def cards(race):
    """Record the first full participant picture of each transition back to the menu."""
    result=[]
    previous='menu'
    for row in lines(race/'turns.jsonl'):
        if row['race_screen']=='menu' and previous=='racing':
            path=race/'pictures'/(row['image_sha256']+'.jpg')
            assert sha256(path.read_bytes()).hexdigest()==row['image_sha256']
            with Image.open(path) as source:
                assert source.size==(640,640)
                score=source.convert('RGB').crop((236,232,426,267))
            result.append((dict(frame=row['frame'],image=row['image_sha256'],
                                score_crop=sha256(score.tobytes()).hexdigest()),score))
        previous=row['race_screen']
    return result


def sheet(root,target, *, pairs=None):
    if pairs is None:
        from pair import PAIRS
        pairs = PAIRS
    unique={}
    for name in pairs:
        for role in ('release','trial'):
            for card,score in cards(root/name/(name+'-'+role)):
                unique.setdefault(card['score_crop'],score)
    entries=sorted(unique)
    out=Image.new('RGB',(400*2,65*((len(entries)+1)//2)), '#f2eee5')
    draw=ImageDraw.Draw(out)
    for i,key in enumerate(entries):
        x,y=(i%2)*400,i//2*65
        draw.text((x+6,y+10),key[:14],fill='black',font=ImageFont.load_default(size=15))
        out.paste(unique[key],(x+170,y))
    out.save(target)
    return entries


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('target',type=Path)
    args=cli.parse_args()
    print(json.dumps(sheet(args.root,args.target)))

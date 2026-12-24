"""Catalog the printed score line on actual result cards for independent transcription."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont



def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def result_frames(turns):
    """The first decision picture after each return to the menu."""
    previous = 'menu'
    for row in turns:
        if row['race_screen'] == 'menu' and previous == 'racing':
            yield row['frame'], row['image_sha256']
        previous = row['race_screen']


def read_cards(frames, picture):
    result = []
    for frame, key in frames:
        raw = picture(key)
        if sha256(raw).hexdigest() != key:
            raise ValueError(f'Wrong original score picture at frame {frame}')
        with Image.open(BytesIO(raw)) as source:
            if source.size != (640, 640):
                raise ValueError(f'Unexpected racing picture dimensions: {source.size}')
            score = source.convert('RGB').crop((236, 232, 426, 267))
        result.append((dict(frame=frame, image=key, score_crop=sha256(score.tobytes()).hexdigest()), score))
    return result


def cards(race):
    frames = result_frames(lines(race / 'turns.jsonl'))
    return read_cards(frames, lambda key: (race / 'pictures' / (key + '.jpg')).read_bytes())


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

"""Illustrate the two measured distances using the delivered game pictures."""
from io import BytesIO
import json
from pathlib import Path
import tarfile
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent

def font(size, bold=False):
    for name in (('Arial Bold.ttf','DejaVuSans-Bold.ttf') if bold else ('Arial.ttf','DejaVuSans.ttf')):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            continue
    return ImageFont.load_default(size)

def render():
    result = json.loads((HERE/'result.json').read_text())
    fork, pickup = result['fork'], result['pickup']
    panels = [(fork['frame'], 'At the turn', f"{fork['hud']['battery']} charge · {fork['steps']} steps to the battery"),
              (pickup['frame'], 'After the pickup', f"{pickup['after_charge']} charge · {pickup['stairs_distance']} steps to the stairs")]
    canvas = Image.new('RGB',(1280,530),'#f8f7f3')
    draw = ImageDraw.Draw(canvas)
    with tarfile.open(HERE/'november.tar.xz') as tape:
        for i,(frame,title,note) in enumerate(panels):
            x=22+i*629
            draw.text((x,15),title,font=font(32,True),fill='#192530')
            draw.text((x,59),note,font=font(22),fill='#374854')
            with Image.open(BytesIO(tape.extractfile(f'branch-{frame}.jpg').read())) as source:
                size=min(source.height/22,source.width/30)
                left,top=(source.width-30*size)/2,(source.height-20*size)/2
                board=source.resize((607,405),Image.Resampling.LANCZOS,box=(left,top,left+size*30,top+size*20))
            canvas.paste(board,(x,103))
    canvas.save(HERE/'return-to-battery.jpg',quality=91,subsampling=0)

if __name__=='__main__':
    render()

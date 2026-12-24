"""Show the independent editor camera alongside the previously recorded optical answers."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

SITE = Path(__file__).resolve().parents[3]/'site'
ROOT = SITE/'word-history'
INK, PAPER, GREEN, RUST = '#183b32', '#f2f4e9', '#2c6d55', '#a8462e'

@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(SITE/'fonts'/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def text(draw, point, value, size, *, bold=False, color=INK):
    draw.text(point,value,font=font(size,bold),fill=color,anchor='lt')


def shot(canvas, key, x, y, scale):
    with Image.open(ROOT/'frames'/(key+'.png')) as im:
        canvas.paste(im.convert('RGB').resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST),(x,y))


def film(dest):
    case = next(c for c in json.loads((ROOT/'readings.json').read_bytes())['cases'] if c['word']=='orbit')
    states = {s['frame']:s for s in case['sequence']}
    dest.parent.mkdir(exist_ok=True,parents=True)
    command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
             '-r','12','-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        def hold(image, seconds):
            data = image.tobytes()
            for _ in range(seconds*12):
                proc.stdin.write(data)

        canvas = Image.new('RGB',(1280,720),PAPER)
        draw=ImageDraw.Draw(canvas)
        text(draw,(52,40),'What happened between these two reads?',47,bold=True)
        text(draw,(53,115),'GNOME Text Editor · original Linux display recording',26)
        for i,(x,title) in enumerate(((55,'First check'),(655,'Last check'))):
            text(draw,(x,232),title,31,bold=True)
            draw.rectangle((x,297,x+518,451),fill='white')
            shot(canvas,case['endpoint_images'][i],x+90,326,6)
        text(draw,(55,548),'All 768 pixels in the selected area match.',40,bold=True)
        text(draw,(55,620),'Both pictures say “orbit”.',30)
        hold(canvas,3)
        for frame,seconds,title,caption in (
            (420,3,'The editor highlights the word.','The colors changed. The same letter shapes still match.'),
            (436,4,'An extra letter appears.','The display reader withdraws its earlier answer.'),
            (457,3,'The original word returns.','The display confirms the earlier reading. No second OCR call.')):
            s=states[frame]
            canvas=Image.new('RGB',(1280,720),PAPER); draw=ImageDraw.Draw(canvas)
            text(draw,(52,40),title,49,bold=True)
            text(draw,(54,127),'Actual camera frame '+str(frame)+' · enlarged editor line',26)
            draw.rectangle((52,204,1228,478),fill='white')
            shot(canvas,s['image'],172,220,7)
            color=GREEN if s['state']=='present' else RUST
            text(draw,(55,517),'SDCP   '+('Confirmed “orbit”' if s['state']=='present' else 'Previous reading interrupted'),35,bold=True,color=color)
            text(draw,(55,598),caption,29)
            hold(canvas,seconds)
        canvas=Image.new('RGB',(1280,720),PAPER); draw=ImageDraw.Draw(canvas)
        text(draw,(52,52),'What the agent received',50,bold=True)
        for y,amount,desc in ((195,'192 bytes','per reply from the display'),(305,'0 images','sent back for these checks'),(415,'8 of 8','words had a break and return despite identical endpoints')):
            text(draw,(55,y),amount,45,bold=True,color=GREEN); text(draw,(335,y+8),desc,29)
        text(draw,(55,592),'Mousepad and GNOME Text Editor · four previously unseen selections',25)
        hold(canvas,3)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('FFmpeg could not encode the editor comparison')

if __name__ == '__main__':
    film(Path(sys.argv[1]))

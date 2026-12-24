"""Make a side-by-side film exclusively from the verified public-game JPEGs."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


FONTS = Path(__file__).resolve().parents[2] / 'site/fonts'
BG, INK, FAINT, BASE, TRIAL = '#111d23', '#f6f4ee', '#b1c4c8', '#f1b779', '#88e2ba'
WIDTH, HEIGHT = 1280, 720


@lru_cache(maxsize=12)
def font(size, bold):
    return ImageFont.truetype(str(FONTS / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), size)


def label(draw, x, y, text, size, color=INK, bold=False):
    draw.text((x,y), text, font=font(size,bold), fill=color, anchor='lt')


def make(pictures, evidence, destination):
    july = evidence['july_camera']
    layout = dict(parent=(44, BASE, 'Released player'), handoff=(658, TRIAL, 'Revised player'))
    states = {n:{r['frame']:r for r in july[n]['pictures']} for n in layout}
    scenes = [
        (72, 2, 'Both players move down to collect the same battery.'),
        (76, 3, 'The game accepted Down. The release waits. The revision sends Right.'),
        (78, 2, 'Both cameras now show the pickup. The revision can continue.'),
        (82, 3, 'At 4.10 s, the revised player has reached the first square to the right.'),
        (90, 2, 'Same game clock. The revised player is still one square ahead.'),
        (98, 2, 'The camera confirms the lead across several squares.'),
    ]
    destination.parent.mkdir(exist_ok=True, parents=True)
    command = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
               '-s','1280x720','-r','12','-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt',
               'yuv420p','-movflags','+faststart',str(destination)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        def hold(canvas, seconds):
            pixels = canvas.tobytes()
            for _ in range(seconds * 12):
                proc.stdin.write(pixels)

        for frame, seconds, caption in scenes:
            canvas = Image.new('RGB', (WIDTH,HEIGHT), BG)
            draw = ImageDraw.Draw(canvas)
            label(draw,44,32,'When can the player move again?',43,bold=True)
            label(draw,46,95,'Blarglike  /  July 23 practice  /  original game pictures, enlarged',22,FAINT)
            for name, (x,color,title) in layout.items():
                label(draw,x,160,title,29,color,True)
                label(draw,x+420,164,f'{frame/20:.2f} s',26)
                with Image.open(pictures / name / f'{frame}.jpg') as jpeg:
                    # Same fixed rectangle from both original 1600 x 1000 pictures.
                    crop = (397,399,922,660)
                    view = jpeg.crop(crop).resize((572,284),Image.Resampling.NEAREST)
                canvas.paste(view,(x,215))
                at = states[name][frame]['player']
                if at is not None:
                    row,col = divmod(at,30)
                    tile = 1000 / 22
                    left = (1600-30*tile)/2
                    def dot(col,row):
                        return (x + (left+col*tile-crop[0])*572/525,
                                215 + (tile+row*tile-crop[1])*284/261)
                    a, b = dot(col,row),dot(col+1,row+1)
                    if x <= a[0] and b[0] <= x+572:
                        draw.rectangle((*a,*b),outline=color,width=3)
                receipt = max((r for r in july[name]['accepted_inputs'] if r['issued'] <= frame),
                              key=lambda r:r['issued'],default=None)
                if receipt:
                    action = receipt['command'].replace('Arrow','').replace('skip','Wait')
                    label(draw,x,525,f"At {receipt['issued']/20:.1f} s   {action}",23,color)
            label(draw,44,610,caption,27)
            hold(canvas,seconds)

        canvas = Image.new('RGB',(WIDTH,HEIGHT),BG)
        draw = ImageDraw.Draw(canvas)
        label(draw,45,40,'When did the player reach each square?',40,bold=True)
        label(draw,46,112,'First original camera frame with an unambiguous player position',24,FAINT)
        label(draw,46,200,'After the battery',25)
        label(draw,477,200,'Released player',25,BASE)
        label(draw,836,200,'Revised player',25,TRIAL)
        for i,cell in enumerate(('340','341','342','343','344')):
            y = 265+52*i
            label(draw,46,y,f'Square {i+1}',27)
            for x,n in ((477,'parent'),(836,'handoff')):
                label(draw,x,y,f"{july[n]['first_seen_seconds'][cell]:.2f} s",29)
        pair = evidence['pairs']['july23_handoff']
        label(draw,46,560,f"Next floor   {pair['release']['first_new_floor']:.2f} s released   /   {pair['trial']['first_new_floor']:.2f} s revised",27)
        label(draw,46,626,f"30-second peak score   {pair['release']['score']} released   /   {pair['trial']['score']} revised",24,FAINT)
        hold(canvas,4)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('ffmpeg did not finish the film')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pictures',type=Path)
    parser.add_argument('evidence',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    make(args.pictures,json.loads(args.evidence.read_text()),args.output)

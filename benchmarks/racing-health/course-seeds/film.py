"""Render the compared camera pictures at matched game times."""
from argparse import ArgumentParser
from functools import cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[2]/'site/fonts'


@cache
def font(size,bold=False):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def camera(canvas, draw, root, frame, x, size, title):
    path=root/'last-hud.jpg' if frame is None else root/'opening'/f'{frame:05d}.jpg'
    with Image.open(path) as image:
        assert image.size==(640,640)
        field=image.convert('RGB').crop((64,64,576,576)).resize((size,size),Image.Resampling.LANCZOS)
    draw.text((x,116),title,font=font(26,True),fill='#e5edf4')
    canvas.paste(field,(x,166))


def render(root, previous, results, output):
    orange='#ffcd84'
    report=json.loads(results.read_bytes())
    differences=report['differences'].values()
    shared=set.intersection(*(set(c['frames']) for c in differences))
    if not shared:
        raise ValueError('The cameras lack a frame distinguishing all three layouts')
    witness=min(shared,key=lambda f: (abs(f-40), f))
    video=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
                            '-r','10','-i','-','-an','-c:v','libx264','-crf','20','-preset','fast',
                            '-pix_fmt','yuv420p','-movflags','+faststart',str(output)],stdin=subprocess.PIPE)
    try:
        for i in range(180):
            canvas=Image.new('RGB',(1280,720),'#14263a');d=ImageDraw.Draw(canvas)
            if i<40:
                frame=24 if i<12 else 40
                title='Two gateway seeds. One stock layout.'
                for x,name,label in ((140,'july-release','July run'),(728,'september-release','September run')):
                    camera(canvas,d,previous/name,frame,x,410,label)
                sub=f'Archived cameras  /  {frame/20:.1f} game seconds'
                note='The orange obstacles appear in the same places.'
            else:
                finish=i>=150
                if i<70:
                    frame=12+4*((i-40)//2)
                elif i<95:
                    frame=witness
                else:
                    frame=min(240,witness+4*((i-95)//2))
                title='Three layouts. One released driver.'
                sub='Final delivered picture  /  29.8 game seconds' if finish else f'Same gateway seed and clock  /  {frame/20:.1f} game seconds'
                for x,name,label in ((48,'stock','Stock course'),(464,'layout-a','Practice A'),(880,'layout-b','Practice B')):
                    camera(canvas,d,root/name,None if finish else frame,x,352,label)
                    if finish:
                        d.text((x,535),f"{report['races'][name]['score']} points",font=font(29,True),fill=orange)
                if finish:
                    note=f"Course A repeat: {report['repeat']['matched_controls']} of 149 moves matched. Score: {report['races']['repeat-a']['score']}."
                else:
                    note='Each camera shows the original game with its own obstacle layout.'
            d.text((48,22),title,font=font(42,True),fill='#f7f4e9')
            d.text((50,78),sub,font=font(22),fill='#b4c8d6')
            d.line((48,617,1232,617),fill='#496079',width=1)
            d.text((48,642),note,font=font(25),fill='#f1e6d0')
            video.stdin.write(canvas.tobytes())
    finally:
        video.stdin.close()
        if video.wait():
            raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for name in ('races','previous','results','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.races,a.previous,a.results,a.output)

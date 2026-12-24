"""Render the real competition-practice cameras on the same game clock."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[4]/'site/fonts'
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from transfer_score import decode, marks
PAPER, INK, BASE, TRIAL = '#142128', '#edf5ec', '#fac098', '#9adebe'

@lru_cache
def font(size, bold):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)

def text(draw,x,y,words,size,color=INK,bold=False):
    draw.text((x,y),words,font=font(size,bold),fill=color,anchor='lt')

def camera(game):
    turns = [json.loads(t) for t in (game/'turns.jsonl').read_bytes().splitlines()]
    packets = json.loads((game/'pictures.json').read_bytes())
    pictures = {round(t*20):key for p in packets for t,key in p['recent']}
    received = {t['frame']:t['params'].get('key','wait').replace('Arrow','') for t in turns}
    return game/'pictures',pictures,received

def draw_camera(canvas,draw,source,frame,x,title,color,area):
    root,photos,controls=source
    key=photos[frame]
    jpeg=(root/(key+'.jpg')).read_bytes()
    assert sha256(jpeg).hexdigest()==key
    with Image.open(BytesIO(jpeg)) as picture:
        assert picture.size==(920,760)
        w=570
        h=round(w*(area[3]-area[1])/(area[2]-area[0]))
        view=picture.crop(area).resize((w,h),Image.Resampling.LANCZOS)
    text(draw,x,146,title,27,color,True)
    top=204
    canvas.paste(view,(x,top))
    frog,terminal=decode(jpeg)
    active=[(px,py) for px,py,_ in marks(frog) if 48<py<300 and area[0]+18<px<area[2]-18]
    if not terminal and len(active)==1:
        px,py=active[0]
        cx=x+(px-area[0])*w/(area[2]-area[0])
        cy=top+(py-area[1])*h/(area[3]-area[1])
        radius=w*19/(area[2]-area[0])
        draw.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline='white',width=3)
    last=max((n for n in controls if n<=frame),default=None)
    if last is not None:
        text(draw,x,top+h+12,f'{last/20:.1f} s   {controls[last]}',24,color)

def film(root, record, destination):
    pairs=record['pairs']
    full=pairs['ubuntu']
    difference=full['comparison']['first_difference']
    a,b=(camera(root/'ubuntu/cameras'/role) for role in ('release','trial'))
    anchor=difference['frame']
    assert a[1][anchor]==b[1][anchor] and a[2][anchor]=='Left' and b[2][anchor]=='wait' and b[2][anchor+4]=='Right'
    ends=json.loads(Path(__file__).with_name('linux-endings.json').read_bytes())
    lost=ends['release']['first_frame']; won=ends['trial']['first_frame']
    assert len(full['release']['occupied_bays'])==3 and len(full['trial']['occupied_bays'])==5
    right=(290,0,870,300)
    left=(0,0,580,300)
    wide=(0,0,870,370)
    destination.parent.mkdir(exist_ok=True,parents=True)
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20',
         '-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        def write(canvas, count=1):
            data=canvas.tobytes()
            for _ in range(count):
                proc.stdin.write(data)
        def scene(f,area,caption):
            canvas=Image.new('RGB',(1280,720),PAPER); draw=ImageDraw.Draw(canvas)
            text(draw,44,27,'When is it worth waiting 0.20 seconds?',43,bold=True)
            text(draw,45,92,'Frogger · same July course · two independent Linux games',23)
            draw_camera(canvas,draw,a,f,45,'Released player',BASE,area)
            draw_camera(canvas,draw,b,f,660,'Experimental player',TRIAL,area)
            text(draw,1055,147,f'{f/20:.2f} s',26)
            text(draw,44,605,caption,26)
            return canvas
        for f in range(anchor-30,anchor):
            write(scene(f,right,'Both players have brought three frogs home.'))
        write(scene(anchor,right,'The released player jumps left. The revision waits on the moving log.'),48)
        for f in range(anchor+1,anchor+5):
            write(scene(f,right,'Same camera until the first hop is visible.'))
        write(scene(anchor+4,right,'After 0.20 seconds the revision can jump right.'),34)
        for f in range(anchor+5,lost+20):
            write(scene(f,right,'The revised frog reaches the rightmost bay.'))
        write(scene(lost+20,wide,'Three frogs and Game Over on the left. Four frogs on the right.'),40)
        for f in range(won-55,won+13):
            write(scene(f,left,'Later in the same games, the revised player reaches the last open bay.'))
        write(scene(won+13,wide,'The final game pictures say Game Over and You Win!'),44)
        canvas=Image.new('RGB',(1280,720),PAPER); draw=ImageDraw.Draw(canvas)
        text(draw,48,47,'How many frogs reached home?',46,bold=True)
        text(draw,48,131,'Distinct occupied bays confirmed on the original camera',24)
        text(draw,600,223,'Released',27,BASE,True);text(draw,900,223,'Experimental',27,TRIAL,True)
        for i,(name,label) in enumerate((('july','July · 90 s'),('may','May · 90 s'),('november','November · 90 s'),('ubuntu','July · full clock'))):
            y=285+i*69;case=pairs[name]
            text(draw,48,y,label,29)
            for x,role in ((600,'release'),(900,'trial')):
                text(draw,x,y,str(len(case[role]['occupied_bays'])),33,bold=True)
        text(draw,48,605,'All three 90-second pairs had identical controls and camera pictures.',23)
        write(canvas,72)
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('FFmpeg could not write the original game film')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','record','output'):p.add_argument(name,type=Path)
    args=p.parse_args();film(args.root,json.loads(args.record.read_bytes()),args.output)

"""Compare two recorded attempts at the same doorway and show the actual margins."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'decision-clock'))
from film import camera, text, PAPER, INK, BASE, TRIAL


def film(root, picks, panel, output):
    output.parent.mkdir(parents=True,exist_ok=True)
    names=('release','trial')
    games={role:camera(root/picks['course']/'cameras'/role) for role in names}
    hop={role:picks[role] for role in names}
    assert hop['release']['bay']==hop['trial']['bay']
    assert hop['release']['margin_px']==-2 and hop['trial']['landed_in_bay']
    first=hop['release']['decision_frame']
    gap=hop['trial']['decision_frame']-first
    def original(role,tick):
        directory,frames,_=games[role]
        data=(directory/(frames[tick]+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==frames[tick]
        with Image.open(BytesIO(data)) as im:
            return im.convert('RGB')
    def scene(offset, lens=False):
        page=Image.new('RGB',(1280,720),PAPER)
        draw=ImageDraw.Draw(page)
        text(draw,48,34,'The frog missed by two pixels.',48,bold=True)
        text(draw,49,107,('Magnified 0.35 seconds after each jump' if lens else f"June practice course  /  The first {picks['matched_pictures_at_first_different_control']} pictures were identical"),24)
        for x,role,label,color in ((48,'release','Earlier player',BASE),(663,'trial','Width check',TRIAL)):
            event=hop[role]
            tick=event['airborne_frame'] if lens else first+offset
            age=tick-event['decision_frame']
            a,b=event['bay_edges']
            center=(a+b)//2
            im=original(role,tick)
            text(draw,x,180,label,32,color,True)
            text(draw,x,231,f'Game clock  {tick/20:.2f} s',21)
            width,height=560,304
            box=(center-70,13,center+70,89) if lens else (center-140,4,center+140,156)
            view=im.crop(box).resize((width,height),Image.Resampling.NEAREST)
            y=279
            page.paste(view,(x,y))
            scale=width/(box[2]-box[0])
            if lens:
                # Two short white ticks show the actual opening boundaries.
                for edge in (a,b):
                    xx=round(x+(edge-box[0])*scale)
                    draw.line((xx,y+11,xx,y+45),fill='white',width=3)
                l,r=event['green_sprite_edges']
                for edge in (l,r):
                    xx=round(x+(edge-box[0])*scale)
                    draw.line((xx,y+159,xx,y+183),fill=color,width=3)
            margin=event['margin_px']
            if lens:
                words=(f'{abs(margin)} px outside the bay' if margin<0 else f'{margin} px inside the bay')
            elif age>=9:
                words=('Frog stayed in the bay' if event['landed_in_bay'] else 'Frog returned to the start')
            elif age<0:
                words=('Wait on the log' if role=='trial' and offset>=0 else 'Before the jump')
            else:
                words='Jump issued'
            text(draw,x,609,words,28,color,True)
        if not lens and offset>=0:
            text(draw,49,671,f'The width check waited {gap/20:.2f} seconds for the log to carry the frog farther right.',22)
        return page
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
             '-r','20','-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',
             '-movflags','+faststart',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as process:
        def write(page,count=1):
            data=page.tobytes()
            for _ in range(count):
                process.stdin.write(data)
        for offset in range(-19,19):
            write(scene(offset),2 if offset<7 else 1)
            if offset==0: write(scene(0),25)
            if offset==7+gap: write(scene(offset,True),76)
        write(scene(18),35)
        end=Image.new('RGB',(1280,720),PAPER)
        draw=ImageDraw.Draw(end)
        text(draw,48,42,'Frogs home in 90 seconds',47,bold=True)
        text(draw,48,120,'Five open bays at the start of each course.',25)
        text(draw,540,216,'Earlier player',28,BASE,True)
        text(draw,840,216,'Width check',28,TRIAL,True)
        for i,(name,case) in enumerate(panel['courses'].items()):
            y=282+69*i
            text(draw,50,y,name.title()+('  (known loss)' if name=='march' else ''),31)
            for role,x,color in (('release',545,BASE),('trial',845,TRIAL)):
                text(draw,x,y,str(len(case[role]['occupied_bays'])),37,color,True)
        text(draw,50,603,'Both won June. The earlier player took 84.2 seconds. The revision took 78.8.',24)
        text(draw,50,656,'April, June and August were registered before either player saw them.',21)
        write(end,82)
        process.stdin.close()
        if process.wait():
            raise RuntimeError('Could not encode the comparison')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ('root','picks','panel','output'):
        cli.add_argument(key,type=Path)
    args=cli.parse_args()
    film(args.root,json.loads(args.picks.read_bytes()),json.loads(args.panel.read_bytes()),args.output)

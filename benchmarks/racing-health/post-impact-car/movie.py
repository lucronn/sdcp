"""Render the post-impact camera, simultaneous live drives and the measured score tables."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera,FPS,PAPER,MUTED,text


def read(p):
    return json.loads(p.read_bytes())


def render(root, out):
    primary=read(HERE/'primary.json')
    crossed=read(HERE/'recovery/results.json')
    names=('holdout4','new3','z3','s','t','v')
    card=read(HERE/'readings.json')['life1-control']
    groups=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    group='primary-repeat' if 'holdout4' in groups.get('primary',[]) else 'primary'
    pair=root/group/'holdout4'
    cameras=[Camera(pair/('holdout4-'+role)) for role in ('release','trial')]
    board=cameras[0].at(card['frame'],512)
    assert cameras[0].frames[card['frame']]==card['image']
    x,y,_=card['new']
    crop=(x*2-80,y*2-55,x*2+80,y*2+41)
    zoom=board.crop(crop).resize((520,312),Image.Resampling.NEAREST)
    pen=ImageDraw.Draw(zoom)
    left,top=(64*3.25,39*3.25)
    for sign,pos in ((-1,round(left)-3),(1,round(left+32*3.25)+2)):
        edge=round(top)
        pen.line([(pos+sign*12,edge),(pos,edge),(pos,edge+34)], fill='white',width=3)
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for f in range(32*FPS):
            img=Image.new('RGB',(1280,720),PAPER); d=ImageDraw.Draw(img)
            if f<6*FPS:
                text(d,46,31,'Where did the car go?',50,bold=True)
                text(d,48,110,'44.80 seconds into the race. Orange debris covers the blue car.',27,MUTED)
                img.paste(zoom,(45,214))
                text(d,614,223,'The old reader lost it.',34,bold=True)
                text(d,614,295,'The edges are still in the picture.',28)
                text(d,614,348,'The new reader checks both sides',28)
                text(d,614,390,'across several rows of pixels.',28)
                text(d,615,500,'The car is 16 pixels wide.',25,MUTED)
                text(d,48,647,'Original participant camera, enlarged. Brackets mark the measured sides.',23,MUTED)
            elif f<15*FPS:
                tick=868+(f-6*FPS)//2
                text(d,45,23,'Now let both notebooks drive.',46,bold=True)
                text(d,47,95,f'Identical road and time limit. Race clock {tick/FPS:.2f} s. Half speed.',26,MUTED)
                for i,(cam,title) in enumerate(zip(cameras,('Selected racer','New camera reader'))):
                    x0=82+604*i
                    text(d,x0,160,title,30,bold=True);img.paste(cam.at(tick,421),(x0,212))
                ref=primary['roads']['holdout4']
                text(d,50,659,'Best pictured life   '+str(ref['release']['best'])+' points, selected     /     '+str(ref['trial']['best'])+' points, new reader',24,MUTED)
            elif f<23*FPS:
                text(d,45,26,'Does one sideways tick change the finish?',43,bold=True)
                text(d,47,99,'Four separate races. Only the second key in the recovery reply was exchanged.',25,MUTED)
                for x0,title in ((51,'Approach'),(470,'Recovery change'),(946,'Life points')):
                    text(d,x0,184,title,26,bold=True)
                for i,(life,duration) in enumerate(((1,'double'),(1,'triple'),(2,'double'),(2,'triple'))):
                    name=f'life{life}-{duration}'
                    r=crossed.get('cross-repeat/'+name,crossed['cross/'+name])
                    yy=259+82*i
                    text(d,51,yy,f'Life {life}, '+('100' if duration=='double' else '150')+' ms right',27)
                    change='Up to right' if r['accepted'][1]==['ArrowRight'] else 'Right to up'
                    text(d,470,yy,change,27)
                    values=r.get('points')
                    text(d,946,yy,' → '.join(map(str,values)) if values else 'Unresolved',29,bold=True)
                text(d,50,657,'Every later move came from the same racer.',24,MUTED)
            else:
                text(d,45,23,'Six roads, two general racers',45,bold=True)
                text(d,47,97,'Best pictured score in one life and number of crashes. Two minutes per road.',25,MUTED)
                for x0,title in ((53,'Road'),(433,'Selected racer'),(857,'New reader')):
                    text(d,x0,168,title,27,bold=True)
                for i,name in enumerate(names):
                    yy=236+61*i;row=primary['roads'][name]
                    text(d,53,yy,{'holdout4':'680443','new3':'600198'}.get(name,name.upper()),28)
                    for x0,role in ((433,'release'),(857,'trial')):
                        r=row[role];n=r['crashes']
                        text(d,x0,yy,f"{r['best']} pts  /  {n} crash"+('' if n==1 else 'es'),27,bold=True)
                text(d,48,655,'Practice scores come from the original game pictures.',24,MUTED)
            encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args()
    render(a.root,a.out)

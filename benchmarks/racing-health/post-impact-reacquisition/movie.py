"""Compare the selected release, the first edge reader and missing-car-only reader on live cameras."""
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


def folder(study,root,road):
    repeats=read(study/'repeats.json') if (study/'repeats.json').exists() else {}
    return root/('primary-repeat' if road in repeats.get('primary',[]) else 'primary')/road


def render(root, previous, out):
    old=HERE.parent/'post-impact-car'
    baseline=read(old/'primary.json')['roads']
    revised=read(HERE/'primary.json')['roads']
    q=read(HERE/'qualification.json')
    cams={}
    for road in ('t','holdout4'):
        before=folder(old,previous,road)
        now=folder(HERE,root,road)
        cams[road]=[Camera(now/(road+'-release')),Camera(before/(road+'-trial')),Camera(now/(road+'-trial'))]
        assert baseline[road]['release']['layout']==revised[road]['release']['layout']
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for f in range(26*FPS):
            img=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(img)
            if f<16*FPS:
                first=f<8*FPS
                road='t' if first else 'holdout4'
                tick=(27 if first else 872)+(f%(8*FPS))//2
                heading='Road T · the car was still visible' if first else 'Road 680443 · the old reader lost the car'
                text(d,40,26,heading,44,bold=True)
                text(d,42,99,'Three independent Linux races. Same layout and race clock. Half speed.',25,MUTED)
                sizes=[revised[road]['release'],baseline[road]['trial'],revised[road]['trial']]
                for i,(camera,label,r) in enumerate(zip(cams[road],('Selected release','First edge reader','Only if car is missing'),sizes)):
                    x=34+418*i
                    text(d,x,183,label,27,bold=True); img.paste(camera.at(tick,371),(x,239))
                    text(d,x,630,f"Best life   {r['best']} points",24,bold=True)
                text(d,43,681,f'Race clock   {tick/FPS:.2f} s',21,MUTED)
            else:
                text(d,43,29,'What changed on the six roads?',46,bold=True)
                text(d,46,101,'Best pictured score in one life. Each notebook had two minutes on each road.',25,MUTED)
                for x,label in ((51,'Road'),(315,'Selected release'),(627,'First edge reader'),(957,'Missing car only')):
                    text(d,x,178,label,24,bold=True)
                for i,name in enumerate(('holdout4','new3','z3','s','t','v')):
                    y=244+i*53
                    text(d,51,y,{'holdout4':'680443','new3':'600198'}.get(name,name.upper()),26)
                    for x,data in zip((315,627,957),(revised[name]['release'],baseline[name]['trial'],revised[name]['trial'])):
                        text(d,x,y,str(data['best']),27,bold=True)
                roles=q['totals']
                text(d,46,603,f"{q['tested_roads']} tested roads. Selected release {roles['release']['crashes']} crashes / missing-car reader {roles['trial']['crashes']}.".replace(';',' /'),25,MUTED)
                if q['tested_roads']>6:
                    text(d,46,655,f"Combined scores   {roles['release']['best']:,} selected release   /   {roles['trial']['best']:,} missing-car reader.",24,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('ffmpeg failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','previous','out'):cli.add_argument(arg,type=Path)
    a=cli.parse_args();render(a.root,a.previous,a.out)

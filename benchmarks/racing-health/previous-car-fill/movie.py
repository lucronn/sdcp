"""Show the driver's last clear pictures and the registered whole-race comparisons."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera,FPS,PAPER,MUTED,text


def read(p):return json.loads(p.read_bytes())


def render(root,out):
    report=read(HERE/'primary.json')
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    def cam(group,road,role):
        actual=group+'-repeat' if road in repeats.get(group,[]) else group
        return Camera(root/actual/road/(road+'-'+role))
    frames={}
    for road,tick in (('holdout4',892),('t',1852)):
        camera=cam('primary',road,'release')
        for offset in (0,4):
            board=camera.at(tick+offset,512)
            y=232 if road=='holdout4' else 220
            frames[road,offset]=board.crop((185,2*y-58,327,2*y+40)).resize((337,233),Image.Resampling.NEAREST)
    left,right=[cam('primary','holdout4',r) for r in ('release','trial')]
    target=report['roads']['holdout4']
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',out]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for f in range(29*FPS):
            img=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(img)
            if f<8*FPS:
                text(d,45,24,'What did the car look like before the hit?',43,bold=True)
                text(d,47,92,'Two real approaches. Each pair of pictures is 0.20 seconds apart.',25,MUTED)
                for i,(road,title,prior) in enumerate((('holdout4','Road 680443','Already damaged'),('t','Road T','Full before this hit'))):
                    y=153+256*i
                    text(d,46,y+38,title,31,bold=True);text(d,46,y+97,prior,25,MUTED)
                    for j,tick in enumerate((0,4)):img.paste(frames[road,tick],(360+401*j,y))
                text(d,400,678,'Before impact',22,MUTED);text(d,805,678,'Orange over the car',22,MUTED)
            elif f<17*FPS:
                tick=868+(f-8*FPS)//2
                text(d,46,24,'Road 680443 · both racers choose every turn',40,bold=True)
                text(d,48,92,f'Race clock {tick/FPS:.2f} s. The cameras advance together at half speed.',25,MUTED)
                for i,(camera,title,role) in enumerate(((left,'Previous racer','release'),(right,'Remembers the last reading','trial'))):
                    x=75+i*603;text(d,x,165,title,28,bold=True)
                    img.paste(camera.at(tick,420),(x,216))
                    p=target[role];n=p['crashes']
                    text(d,x,653,f"{p['best']} points  /  {n} crash"+('' if n==1 else 'es'),26,bold=True)
            else:
                text(d,45,25,'One crash course and five rematches',44,bold=True)
                text(d,47,94,'Best score in a single life. Both racers got two minutes on each road.',24,MUTED)
                xs=(54,435,807)
                for x,label in zip(xs,('Road','Previous racer','Last reading added')):
                    text(d,x,161,label,27,bold=True)
                names=(('holdout4','680443'),('new3','600198'),('z3','Z3'),('s','S'),('t','T'),('v','V'))
                for i,(road,name) in enumerate(names):
                    y=220+i*52
                    text(d,xs[0],y,name,27)
                    pair=report['roads'][road]
                    for x,role in zip(xs[1:],('release','trial')):
                        score=pair[role]
                        text(d,x,y,str(score['best']),28,bold=road=='holdout4')
                for x,role in zip(xs[1:],('release','trial')):
                    totals=report['totals'][role]
                    n=totals['crashes']
                    text(d,x,553,f"{totals['best']:,} pts / {n} crash"+('' if n==1 else 'es'),27,bold=True)
                text(d,xs[0],553,'All six',27,bold=True)
                text(d,53,650,'Original Linux practice cameras, scorecards and accepted controls.',23,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('ffmpeg failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path);cli.add_argument('out',type=Path)
    a=cli.parse_args();render(a.root,a.out)

"""Show the actual camera obstacles under a coasting car, followed by the measured road scores."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent
HEALTH=HERE.parent
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from film import Camera,FPS,PAPER,MUTED,text

RED='#b22b31'
TEAL='#007869'


def read(path):
    return json.loads(path.read_bytes())


def render(root,output):
    data=read(HERE/'primary.json')
    paths=read(HEALTH/'recovery-reply-exchange/pictured-paths.json')
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    def camera(road,role):
        group='primary-repeat' if road in repeats.get('primary',[]) else 'primary'
        return Camera(root/group/road/(road+'-'+role))
    tiles={}
    for road in ('holdout4','fresh5'):
        row=paths[road]
        cam=camera(road,'release')
        assert cam.frames[row['frame']]==row['image']
        picture=cam.at(row['frame'],512)
        px,py,_=row['car']
        left=max(0,min(512-240,2*px-120))
        top=max(0,min(512-250,2*py-175))
        coasting=row['programs']['release']
        for count in range(1,5):
            img=picture.copy();d=ImageDraw.Draw(img)
            for i,((x,y),hits) in enumerate(zip(coasting['centers'][:count],coasting['overlap_pixels'][:count],strict=True),1):
                cy=y-round((4+i)*row['scroll_speed'])
                d.rectangle((2*(x-8),2*(cy-8),2*(x+8)+1,2*(cy+8)+1),outline=RED if hits else TEAL,width=2)
            tiles[road,count]=img.crop((left,top,left+240,top+250)).resize((374,390),Image.Resampling.NEAREST)
    cameras={role:camera('holdout4',role) for role in ('release','trial')}
    source=read(HERE/'qualification.json')
    groups={g:read(HERE/(g+'.json')) for g in ('primary','remaining','unseen') if (HERE/(g+'.json')).exists()}
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for f in range(29*FPS):
            img=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(img)
            if f<10*FPS:
                text(d,47,23,'Can the car wait for another picture?',43,bold=True)
                text(d,48,92,'Each box checks the existing path against the road visible now.',25,MUTED)
                count=min(4,1+f//(2*FPS))
                for j,(road,title) in enumerate((('holdout4','Road 680443'),('fresh5','Road 518136'))):
                    x=73+615*j
                    text(d,x,153,title,27,bold=True);img.paste(tiles[road,count],(x,204))
                    hits=paths[road]['programs']['release']['overlap_pixels'][:count]
                    text(d,x,617,f'{sum(bool(v) for v in hits)} of {count} boxes touch orange edges',24,bold=True)
                text(d,48,679,'Red touches a measured obstacle. Green is clear. Each step is 50 ms.',21,MUTED)
            elif f<18*FPS:
                tick=868+(f-10*FPS)//2
                text(d,47,21,'Both drivers choose their own controls',40,bold=True)
                text(d,47,87,f'Road 680443 at {tick/FPS:.2f} seconds. Cameras shown at half speed.',24,MUTED)
                for j,(role,label) in enumerate((('release','Previous racer'),('trial','Checks its next four ticks'))):
                    x=72+j*612;text(d,x,150,label,28,bold=True)
                    img.paste(cameras[role].at(tick,430),(x,196))
                    r=data['roads']['holdout4'][role]
                    text(d,x,645,f"{r['best']} points / {r['crashes']} crash"+('' if r['crashes']==1 else 'es'),25,bold=True)
            else:
                text(d,47,28,'What happened in fresh races?',43,bold=True)
                text(d,49,99,'Scores add the best photographed life on each road.',25,MUTED)
                for x,label in ((48,'Roads'),(532,'Previous racer'),(900,'Four-tick check')):
                    text(d,x,189,label,26,bold=True)
                for i,(g,label) in enumerate((('primary','Three disputed roads'),('remaining','Other 35 familiar roads'),('unseen','Eight new roads'))):
                    if g not in groups:continue
                    y=267+i*78;text(d,48,y,label,26)
                    for x,role in ((532,'release'),(900,'trial')):
                        a=groups[g]['totals'][role];crashes=a['crashes']
                        text(d,x,y,f"{a['best']:,} / {crashes} crash"+('' if crashes==1 else 'es'),24,bold=True)
                caption=('I selected the four-tick check for the contest.' if source['passed'] else 'I kept the previous contest notebook.')
                text(d,48,554,caption,31,bold=True)
                text(d,49,653,f"{source['tested_roads']} pairs on Linux. Original participant cameras, accepted keys and scorecards.",22,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Movie encoding failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path);cli.add_argument('output',type=Path)
    args=cli.parse_args();render(args.root,args.output)

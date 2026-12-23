"""Render native side-by-sides on S and T and the registered six-course results."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'last-clear-turn'))
from film import Camera,FPS,MUTED,PAPER,text


def render(root,dest):
    roads=json.loads((HERE/'primary.json').read_bytes())['roads']
    cameras={name:[Camera(root/name/(name+'-'+role)) for role in ('release','trial')] for name in ('s','t')}
    starts={}
    for name, cams in cameras.items():
        common=set(cams[0].frames)&set(cams[1].frames)
        crash=roads[name]['release']['crash_frames'][0] if roads[name]['release']['crash_frames'] else 500
        starts[name]=min((t for t in common if all(t+i in common for i in range(9*FPS))),key=lambda t:abs(t-crash+3*FPS))
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-',
         '-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as out:
        for f in range(32*FPS):
            image=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(image)
            if f<6*FPS:
                text(d,40,32,'When should the racer ignore debris?',46,bold=True)
                text(d,42,109,'Road S at 18.80 seconds',27,MUTED)
                image.paste(cameras['s'][1].at(376,432),(45,191))
                text(d,535,196,'The driver checks three things.',32,bold=True)
                text(d,535,276,'Does the car have two rows of health or less?',27)
                text(d,535,347,'Will its queued keys still leave it off the stripe?',27)
                text(d,535,418,'Do the blue flecks lack a solid square?',27)
                text(d,535,539,'If so, it filters debris before choosing its move.',26,bold=True)
            elif f<24*FPS:
                name='s' if f<15*FPS else 't'
                tick=starts[name]+f-(6 if name=='s' else 15)*FPS
                text(d,43,24,'Road '+name.upper()+'    /    original practice races',43,bold=True)
                text(d,45,99,'Same moment in each race. The scores below cover the full two minutes.',25,MUTED)
                for x,role,title,cam in zip((80,694),('release','trial'),('Released driver','Low-health debris reader'),cameras[name],strict=True):
                    text(d,x,153,title,28,bold=True)
                    image.paste(cam.at(tick,417),(x,205))
                    row=roads[name][role]
                    count=row['crashes'];word='crash' if count==1 else 'crashes'
                    text(d,x,641,f"{row['best']} best   /   {count} {word}",25)
                text(d,46,684,f'Race clock  {tick/FPS:.2f} s',21,MUTED)
            else:
                text(d,44,29,'Six roads, twelve full races',45,bold=True)
                text(d,45,105,'Best score in one life  /  crashes',27,MUTED)
                for x,title in ((50,'Road'),(408,'Released driver'),(828,'Low-health reader')):
                    text(d,x,182,title,28,bold=True)
                for i,name in enumerate(('s','t','f','stock','w','x')):
                    y=250+60*i
                    text(d,50,y,'Standard' if name=='stock' else name.upper(),30,bold=True)
                    for x,role in ((408,'release'),(828,'trial')):
                        row=roads[name][role]
                        text(d,x,y,f"{row['best']}  /  {row['crashes']}",30)
                text(d,50,665,'Two minutes per road, 30 seconds on standard. Every first attempt is counted.',22,MUTED)
            out.stdin.write(image.tobytes())
        out.stdin.close()
        if out.wait():
            raise RuntimeError('Unable to encode the road comparison')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args()
    render(a.root.resolve(),a.out.resolve())

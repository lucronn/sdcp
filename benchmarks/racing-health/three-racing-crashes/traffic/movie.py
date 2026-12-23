"""Show the actual production-candidate and selected cameras on the difficult road."""
import argparse
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw
import json

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parents[1]
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from film import Camera,FPS,MUTED,PAPER,text


def render(root,dest):
    report=json.loads((HERE/'primary.json').read_bytes())
    races=report['roads']['z3']
    cams=[Camera(root/'z3'/('z3-'+r)) for r in ('release','trial')]
    # Use a single consecutive native interval covering the release's first crash.
    center=races['release']['crash_frames'][0] if races['release']['crash_frames'] else 765
    ticks=14*FPS
    common=set(cams[0].frames)&set(cams[1].frames)
    start=min((n for n in common if all(n+k in common for k in range(ticks))),key=lambda n:abs(n-(center-6*FPS)))
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
         '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',dest]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for f in range(23*FPS):
            img=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(img)
            if f<ticks:
                tick=start+f
                text(d,39,30,'Can the racer recognize that turn itself?',45,bold=True)
                text(d,42,105,'Same road and clock. The candidate counts the orange obstacles ahead.',26,MUTED)
                for x,role,label,cam in zip((90,705),('release','trial'),('Selected notebook','Three-obstacle reader'),cams,strict=True):
                    text(d,x,160,label,28,bold=True);img.paste(cam.at(tick,411),(x,213))
                    r=races[role]
                    text(d,x,651,f"{r['best']} best life   /   {r['crashes']} crashes",24)
                text(d,43,694,f'Race clock   {tick/FPS:.2f} s',18,MUTED)
            else:
                text(d,42,27,'Six roads, two notebooks',44,bold=True)
                text(d,43,100,'Best score in a single life  /  total crashes',26,MUTED)
                for x,title in ((54,'Road'),(460,'Selected notebook'),(875,'Candidate')):
                    text(d,x,170,title,27,bold=True)
                for i,(road,pair) in enumerate(report['roads'].items()):
                    y=235+i*67
                    label={'z3':'Three-crash road','new1':'Previously unplayed'}.get(road,road.upper())
                    text(d,55,y,label,27)
                    for x,role in ((461,'release'),(876,'trial')):
                        r=pair[role];text(d,x,y,f"{r['best']}  /  {r['crashes']}",29,bold=True)
                text(d,45,674,'Two minutes per notebook on each road. The refill course A runs for 30 seconds.',20,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('ffmpeg could not encode the racing comparison')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('dest',type=Path)
    a=p.parse_args();render(a.root.resolve(),a.dest.resolve())

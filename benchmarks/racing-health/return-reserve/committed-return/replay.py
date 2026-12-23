"""Render the actual three-way racing comparison and the six-road scoreboard."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'last-clear-turn'))
from film import Camera,FPS,PAPER,MUTED,text

ROLES=('release','returning','other')
LABELS=('Released driver','Returning only','All other turns')


def start_at(cameras,wanted,n):
    common=set.intersection(*(set(cam.frames) for cam in cameras))
    return min((t for t in common if all(t+i in common for i in range(n))),key=lambda t:abs(t-wanted))


def render(root,output):
    data=json.loads((HERE/'results.json').read_bytes())
    roads=data['roads']
    # W and X were registered unseen. Break ties by score spread, then road name.
    def spread(name):
        r=roads[name].values()
        return (max(v['crashes'] for v in r)-min(v['crashes'] for v in r),
                max(v['best'] for v in r)-min(v['best'] for v in r),name=='w')
    held=max(('w','x'),key=spread)
    paths=data['paths'][held]
    changes=[v['first_different_request'] for v in paths.values() if v['first_different_request'] is not None]
    fresh_at=max(1,min(changes)-2*FPS) if changes else 3*FPS
    cameras={road:[Camera(root/road/(road+'-'+role)) for role in ROLES] for road in ('t',held)}
    t0=start_at(cameras['t'],max(1,roads['t']['release']['crash_frames'][0]-5*FPS),10*FPS)
    v0=start_at(cameras[held],fresh_at,8*FPS)
    sample=json.loads((HERE.parent/'archived.json').read_bytes())['t']['first']
    original=cameras['t'][0]
    assert original.frames[sample['frame']]==sample['image']
    board=original.at(sample['frame'],434).copy()
    x,y,_=sample['player']
    scale=434/256
    y=round(y*scale);start=round(x*scale);end=round(sample['start_x']*scale)
    pen=ImageDraw.Draw(board)
    pen.line((start,y,end,y),fill='#c51d50',width=4)
    pen.polygon([(end,y),(end+8,y-6),(end+8,y+6)],fill='#c51d50')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-',
         '-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for tick in range(32*FPS):
            canvas=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(canvas)
            if tick<6*FPS:
                text(d,46,32,'The car is already coming back.',48,bold=True)
                text(d,48,112,'Road T, actual camera at 26.20 seconds',26,MUTED)
                canvas.paste(board,(52,190))
                text(d,548,205,'The camera puts the car at x = 140.',32,bold=True)
                text(d,548,266,'Four frames of keys are already queued.',27)
                text(d,548,310,'They bring it back to x = 128, on the stripe.',27)
                text(d,548,422,'I tested two ways to price the next detour.',29,bold=True)
                text(d,548,482,'One checks the return cost only in this situation.',25)
                text(d,548,528,'The other checks it on all the other turns.',25)
            elif tick<24*FPS:
                target='t' if tick<16*FPS else held
                frame=(t0+tick-6*FPS) if target=='t' else (v0+tick-16*FPS)
                label='Road T' if target=='t' else 'Previously unseen road '+target.upper()
                text(d,44,34,label+'   /   three full-length drivers',42,bold=True)
                text(d,47,107,'Synchronized Linux cameras. The captions give the highest score in one life.',26,MUTED)
                for x,cam,role,title in zip((36,452,868),cameras[target],ROLES,LABELS):
                    text(d,x,181,title,29,bold=True);canvas.paste(cam.at(frame,366),(x,235))
                    r=roads[target][role]
                    text(d,x,622,f"{r['best']} best  /  {r['crashes']} crashes",25)
                text(d,46,672,f'Race clock  {frame/FPS:.2f} s',24,MUTED)
            else:
                text(d,45,33,'Six roads, eighteen original races',46,bold=True)
                text(d,47,112,'Best pictured life  /  crashes',28,MUTED)
                for x,label in zip((55,350,660,985),('Road',*LABELS)):
                    text(d,x,202,label,27,bold=True)
                for i,name in enumerate(('s','t','f','stock','w','x')):
                    y=270+59*i
                    label='Standard' if name=='stock' else name.upper()+('  ·  new' if name in ('w','x') else '')
                    text(d,55,y,label,29,bold=True)
                    for x,role in zip((350,660,985),ROLES):
                        r=roads[name][role];text(d,x,y,f"{r['best']}  /  {r['crashes']}",29)
                text(d,55,668,'Each driver got two minutes per road, or 30 seconds on standard.',23,MUTED)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Unable to encode the race film')
    print('Fresh course shown:',held)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('races',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();render(a.races.resolve(),a.output.resolve())

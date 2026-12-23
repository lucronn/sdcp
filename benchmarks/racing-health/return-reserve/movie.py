"""Make a 37-second comparison from the native race cameras and the two measured route plans."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera, FPS, MUTED, PAPER, text


def read(path):
    return json.loads(path.read_bytes())


def clip_start(cameras, wanted, ticks):
    common=set.intersection(*(set(camera.frames) for camera in cameras))
    starts=[t for t in sorted(common) if all(n in common for n in range(t,t+ticks))]
    if not starts:
        raise ValueError('No continuous participant-camera clip of the requested length')
    return min(starts,key=lambda t:abs(t-wanted))


def render(root,dest):
    result=read(HERE/'results.json')
    roads=result['races']
    plans=read(HERE/'routes.json')['departure']
    entry=read(HERE/'archived.json')['s']['last_before_departure']
    full=[Camera(root/'linux/s'/('s-'+r)) for r in ('release','trial')]
    singles=[full[0],*(Camera(root/'moves'/k/'s-player') for k in ('first','departure'))]
    road_t=[Camera(root/'linux/t'/('t-'+r)) for r in ('release','trial')]
    long_start=clip_start(full,218,9*FPS)
    t_start=clip_start(road_t,roads['t']['release']['crash_frames'][0]-3*FPS,8*FPS)
    short_start=clip_start(singles,230,5*FPS)
    stills=[]
    for role in ('release','trial'):
        plan=plans[role]
        assert full[0].frames[entry['frame']]==plan['image']
        im=full[0].at(entry['frame'],420).copy()
        route=plan['route']
        points=[(int((v['x']+.5)*420/256),int((v['pictured_y']+.5)*420/256)) for v in route]
        paint=ImageDraw.Draw(im)
        for i in range(1,len(points)):
            if 0 <= route[i-1]['pictured_y'] < 256 and 0 <= route[i]['pictured_y'] < 256:
                paint.line((points[i-1],points[i]), fill='#b41b52' if route[i]['over_budget'] else '#175763',width=4)
        stills.append(im)
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-',
         '-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for frame in range(37*FPS):
            canvas=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(canvas)
            if frame<8*FPS:
                text(d,45,28,'Can the car afford the trip back?',46,bold=True)
                text(d,49,96,'One picture at 11.40 s. Lines show 26 planned moves. Red marks steps beyond the health budget.',24,MUTED)
                for i,(x,label,role) in enumerate(zip((80,715),('Released driver','Return-budget trial'),('release','trial'))):
                    text(d,x,160,label,32,bold=True);canvas.paste(stills[i],(x,218))
                    count=plans[role]['over_budget_ticks']
                    text(d,x,654,f'{count} of 26 moves beyond its budget',24)
            elif frame<17*FPS:
                tick=long_start+frame-8*FPS
                text(d,45,26,'Two drivers. Same Linux practice road.',43,bold=True)
                text(d,49,93,'The car scores on the green stripe. Off it, the stripe turns purple and health drains.',24,MUTED)
                for x,cam,label in zip((78,716),full,('Released driver','Return-budget trial')):
                    text(d,x,155,label,30,bold=True);canvas.paste(cam.at(tick,450),(x,209))
                text(d,48,669,f'Race clock  {tick/FPS:.2f} s',24,MUTED)
            elif frame<25*FPS:
                tick=t_start+frame-17*FPS
                text(d,45,27,'On road T, the trial gains almost a minute.',42,bold=True)
                text(d,49,95,'Same race clock. The first scorecard appears when the released car crashes.',25,MUTED)
                for x,cam,role,label in zip((78,716),road_t,('release','trial'),('Released driver','Return-budget trial')):
                    text(d,x,154,label,30,bold=True);canvas.paste(cam.at(tick,410),(x,207))
                    first=roads['t'][role]['crash_frames'][0]/FPS
                    points=roads['t'][role]['first_life']
                    text(d,x,627,f'First life   {points} points in {first:.2f} s',24)
                text(d,48,674,f'Race clock  {tick/FPS:.2f} s',23,MUTED)
            elif frame<30*FPS:
                tick=short_start+frame-25*FPS
                text(d,45,26,'What if I change just one decision?',43,bold=True)
                text(d,48,93,'Three full races. The released driver handles every other turn.',25,MUTED)
                for x,cam,(group,role),label in zip((40,454,866),singles,(('s','release'),('first','player'),('departure','player')),
                                                   ('Released driver','Wait at 6.00 s','Wait at 11.40 s')):
                    text(d,x,173,label,27,bold=True);canvas.paste(cam.at(tick,360),(x,228))
                    points=roads[group][role]['first_life']
                    text(d,x,608,f'First life   {points} points',25)
                text(d,48,672,f'Race clock  {tick/FPS:.2f} s',24,MUTED)
            else:
                text(d,45,34,'What counted over the whole race',46,bold=True)
                text(d,48,109,'Best pictured life and crashes per entrant',28,MUTED)
                for x,label in zip((65,495,875),('Practice road','Released driver','Return-budget trial')):
                    text(d,x,218,label,29,bold=True)
                for i,key in enumerate(('s','t','stock','mac-s')):
                    y=291+73*i
                    name={'s':'Linux S','t':'Linux T','stock':'Linux standard','mac-s':'Mac S'}[key]
                    text(d,65,y,name,32,bold=True)
                    for x,role in zip((495,875),('release','trial')):
                        r=roads[key][role]
                        text(d,x,y,f"{r['best']}   /   {r['crashes']}",32)
                text(d,65,628,'S and T ran for two minutes. Standard ran for 30 seconds.',26,MUTED)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();render(a.root.resolve(),a.output.resolve())

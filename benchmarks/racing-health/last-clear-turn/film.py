"""Render the live interventions, full-length pair and nine-road results from the original pictures."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'successive-obstacles'))
from obstacle_film import FPS, INK, GREEN, MUTED, PAPER, text


class Camera:
    def __init__(self,folder):
        self.folder=folder
        self.frames={}
        for line in (folder/'packets.jsonl').read_bytes().splitlines():
            self.frames.update({round(t*FPS):key for t,key in json.loads(line)['frames']})

    @lru_cache(maxsize=24)
    def at(self,tick,size):
        key=self.frames[tick]
        raw=(self.folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        from io import BytesIO
        with Image.open(BytesIO(raw)) as img:
            return img.convert('RGB').crop((64,64,576,576)).resize((size,size),Image.Resampling.NEAREST)


def film(probes,races,output):
    data=json.loads((HERE/'results.json').read_bytes())
    diagnostic=json.loads((HERE/'probe-results.json').read_bytes())
    choice=next(r for r in json.loads((HERE/'pictured-choice.json').read_bytes()) if r['road']=='s' and r['frame']==284)
    cases=('release','288-down','284-idle')
    short=[Camera(probes/batch/name) for batch,name in zip(('a','c','b'),cases)]
    full=[Camera(races/'s'/('s-'+role)) for role in ('release','trial')]
    x0,y0,x1,y1=choice['square']
    board=short[0].at(284,448).copy()
    assert short[0].frames[284]==choice['image']
    overlay=ImageDraw.Draw(board)
    overlay.rectangle((int(x0*1.75)-4,int(y0*1.75)-4,int(x1*1.75)+4,int(y1*1.75)+4),outline='#9a2142',width=3)
    original_frame=diagnostic['release']['crash_frames'][0]
    common=sorted(full[0].frames.keys() & full[1].frames.keys())
    start=min((t for t in common if all(t+i in full[0].frames and t+i in full[1].frames for i in range(8*FPS))),
              key=lambda t:abs(t-(original_frame-3*FPS)))
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for frame in range(34*FPS):
            canvas=Image.new('RGB',(1280,720),PAPER); d=ImageDraw.Draw(canvas)
            if frame<6*FPS:
                text(d,46,35,'One row of health. A refill off to the right.',48,bold=True)
                text(d,49,108,'Road S, original camera at 14.20 seconds',26,MUTED)
                canvas.paste(board,(55,182))
                text(d,555,204,'The stripe pays points.',35,bold=True)
                text(d,556,263,'Leaving it costs health every tick.',28)
                text(d,555,367,'The car steered right for the refill.',31,GREEN,True)
                text(d,555,455,'I changed a single decision and',28)
                text(d,555,496,'replayed the race from the start.',28)
                text(d,555,597,'One decision lasts four frames, or 0.20 s.',24,MUTED)
            elif frame<17*FPS:
                tick=267+(frame-6*FPS)//2
                text(d,44,29,'When was there still time to steer?',46,bold=True)
                text(d,46,100,'Three live runs at half speed. Only the named decision was replaced.',26,MUTED)
                for i,(camera,label,name) in enumerate(zip(short,('Released racer','Down at 14.40 s','Wait at 14.20 s'),cases)):
                    x=44+408*i
                    text(d,x,186,label,29,GREEN if i==2 else INK,True)
                    canvas.paste(camera.at(tick,370),(x,239))
                    crash=diagnostic[name]['crash_frames'][0]
                    text(d,x,632,f'First crash   {crash/FPS:.2f} s',26,bold=True)
                text(d,46,678,f'Race clock   {tick/FPS:.2f} s',22,MUTED)
            elif frame<25*FPS:
                tick=start+frame-17*FPS
                text(d,46,29,'Now let both drivers choose every turn.',44,bold=True)
                text(d,48,99,'Full-length Linux races on S. Both drivers use the participant camera.',26,MUTED)
                for i,(role,label) in enumerate((('release','Released racer'),('trial','Reachable-refill trial'))):
                    x=102+590*i
                    text(d,x,165,label,29,GREEN if i else INK,True)
                    canvas.paste(full[i].at(tick,395),(x,214))
                    row=data['roads']['s'][role]
                    text(d,x,631,f"{row['best']} best life   /   {row['crashes']} crash"+('' if row['crashes']==1 else 'es'),26,bold=True)
                text(d,48,679,f'Race clock   {tick/FPS:.2f} s',22,MUTED)
            else:
                text(d,50,25,'Nine roads, two notebooks',46,bold=True)
                text(d,52,95,'Best pictured score in one life / crashes. Each road had the same time limit for both.',23,MUTED)
                cols=(72,502,877)
                for x,label in zip(cols,('Course','Released racer','Reachable-refill trial')):
                    text(d,x,153,label,27,MUTED,True)
                for i,name in enumerate(('s','e','f','o','p','stock','t','u','v')):
                    y=210+49*i
                    text(d,72,y,'Standard' if name=='stock' else name.upper()+(' · unseen' if name in ('t','u','v') else ''),28,bold=True)
                    for x,role in zip(cols[1:],('release','trial')):
                        r=data['roads'][name][role]
                        text(d,x,y,f"{r['best']}  /  {r['crashes']}",28,bold=True)
                text(d,72,674,'Two minutes each. The standard course ran for 30 seconds.',23,MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('probes','races','output'):p.add_argument(n,type=Path)
    a=p.parse_args(); film(a.probes,a.races,a.output)

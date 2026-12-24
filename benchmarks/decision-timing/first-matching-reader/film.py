"""Show the original camera openings beside the measured time to make the first decision."""
import argparse
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'moving-lanes/transfer/decision-clock'))
from film import text, PAPER, INK, BASE, TRIAL

SILVER='#a7b9c1'
NAMES={'river':'Cross the river','lines':'Play three in a row','corridor':'Find the maze exit'}


def show(cameras, times, live, output):
    output.parent.mkdir(parents=True,exist_ok=True)
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
             '-r','20','-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    peak=max(v for case in times['games'].values() for v in case['first_turn_cpu_ms'].values())
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        def write(page,count=1):
            raw=page.tobytes()
            for _ in range(count):
                proc.stdin.write(raw)
        for name,label in NAMES.items():
            game=cameras/name
            packets=json.loads((game/'pictures.json').read_bytes())
            frames={round(t*20):key for p in packets for t,key in p['recent']}
            ordered=sorted(frames)
            times_ms=times['games'][name]['first_turn_cpu_ms']
            assert times['games'][name]['identical_controls']
            for tick in range(1,ordered[-1]+1):
                f=ordered[bisect_right(ordered,tick)-1]
                key=frames[f]
                data=(game/'pictures'/(key+'.jpg')).read_bytes()
                assert sha256(data).hexdigest()==key
                with Image.open(BytesIO(data)) as im:
                    picture=ImageOps.contain(im.convert('RGB'),(655,430),Image.Resampling.LANCZOS)
                page=Image.new('RGB',(1280,720),PAPER)
                d=ImageDraw.Draw(page)
                text(d,46,36,label,52,bold=True)
                text(d,47,110,'Same camera. Same first move.',29)
                page.paste(picture,(45+(655-picture.width)//2,198+(430-picture.height)//2))
                text(d,750,207,'Time to choose the first move',26,bold=True)
                text(d,750,254,'Median CPU time on Mac',21,SILVER)
                for y,role,title,color in ((330,'release','Earlier player',BASE),(473,'trial','Revised player',TRIAL)):
                    t=times_ms[role]
                    text(d,750,y,title,24,color,True)
                    text(d,1045,y,f'{t:.1f} ms',27,INK,True)
                    d.rounded_rectangle((750,y+53,750+round(393*t/peak),y+72),radius=5,fill=color)
                text(d,48,665,f'Original camera at {f/20:.2f} seconds',21,SILVER)
                write(page)
            write(page,45)
        page=Image.new('RGB',(1280,720),PAPER)
        d=ImageDraw.Draw(page)
        text(d,46,39,'When did the organizer get the reply?',47,bold=True)
        text(d,47,119,'Four fresh Ubuntu games on the same April river.',27)
        text(d,48,221,'First reply',28,INK,True)
        text(d,535,221,'Earlier player',28,BASE,True)
        text(d,902,221,'Revised player',28,TRIAL,True)
        for i,(order,case) in enumerate(live['pairs'].items()):
            y=305+88*i
            text(d,48,y,'Earlier ran first' if order=='ab' else 'Revised ran first',29)
            for x,role,color in ((540,'release',BASE),(906,'trial',TRIAL)):
                text(d,x,y,f"{case[role]['first_relay_ms']:.1f} ms",36,color,True)
        got=sum(case['trial']['next_decision']==8 for case in live['pairs'].values())
        old=sum(case['release']['next_decision']==8 for case in live['pairs'].values())
        text(d,48,550,f'The 0.40-second camera reached the earlier player {old}/2 times and the revised player {got}/2.',25)
        text(d,48,640,'Relay time includes preparing the request, running the player and receiving its reply.',21,SILVER)
        write(page,94)
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Could not encode the comparison')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('cameras','timings','live','output'): cli.add_argument(arg,type=Path)
    a=cli.parse_args()
    show(a.cameras,json.loads(a.timings.read_bytes()),json.loads(a.live.read_bytes()),a.output)

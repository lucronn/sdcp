"""Show the recorded Linux approach and the two original camera pictures at the first split."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'successive-obstacles'))
from obstacle_film import FPS, GREEN, INK, MUTED, PAPER, text


def render(race, source, output):
    sys.path.insert(0,str(source))
    import agent
    previous=HERE.parent/'visible-lookahead/first-different-turn'
    known=json.loads((previous/'comparison.json').read_bytes())['release']
    readings=[json.loads((HERE/(role+'-reading.json')).read_bytes()) for role in ('release','trial')]
    metric=json.loads((HERE/'outline.json').read_bytes())
    pics={}
    for b in (race/'packets.jsonl').read_bytes().splitlines():
        packet=json.loads(b)
        for seconds,key in packet['frames']:
            pics[round(seconds*FPS)]=key
        if packet['frame']>=252:
            break
    zooms={}
    for name in ('mac','linux'):
        path=previous/known[name]['image']
        raw=path.read_bytes()
        assert sha256(raw).hexdigest()==path.stem
        zooms[name]=agent.track_image(raw).crop((114,158,142,186)).resize((392,392),Image.Resampling.NEAREST)
    args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-',
          '-an','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for f in range(21*FPS):
            canvas=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(canvas)
            t=f/FPS
            if t<4.5:
                tick=min(252,172+f)
                raw=(race/'pictures'/(pics[tick]+'.jpg')).read_bytes()
                with Image.open(BytesIO(raw)) as im:
                    canvas.paste(im.convert('RGB').crop((64,64,576,576)),(56,137))
                text(d,56,32,'One pixel changed the steering',43,bold=True)
                text(d,60,89,f'Original Linux camera   ·   road F   ·   {tick/FPS:.2f} s',23,MUTED)
                text(d,637,207,'Same first 62 commands',32,bold=True)
                text(d,638,284,'Mac and Linux both showed 66 points',27)
                text(d,638,329,'when their drivers first turned differently.',27)
                text(d,638,410,'The car is the square on the green line.',23,MUTED)
            elif t<15.5:
                fixed=t>=10
                text(d,57,26,'Read the top and bottom edges' if fixed else 'The same car, measured one row apart',42,bold=True)
                text(d,58,88,'Original camera pixels at 12.60 seconds, enlarged',25,MUTED)
                for x,name,title in [(112,'mac','Mac'),(758,'linux','Linux')]:
                    info=readings[int(fixed)]['observations'][name]
                    row=info['player'][1]
                    text(d,x,146,f'{title}   ·   center row {row}',28,INK,True)
                    y=209
                    canvas.paste(zooms[name],(x,y))
                    guide=y+14*(row-158)
                    d.line((x-17,guide,x+45,guide),fill=GREEN,width=4)
                    d.line((x+348,guide,x+409,guide),fill=GREEN,width=4)
                    if not fixed and name=='linux':
                        for px,py in readings[0]['differing_car_pixels']:
                            l=x+(px-114)*14; top=y+(py-158)*14
                            d.rectangle((l-2,top-2,l+15,top+15),outline='#d5463e',width=3)
                text(d,55,641,'Both drivers now go up for two frames, then left for two.' if fixed else 'Two pixels fell outside the Linux color threshold. The outer edges still lined up.',26)
            else:
                old=metric['labeled']-metric['absolute_row_error']['release']['0']
                new=metric['labeled']-metric['absolute_row_error']['trial']['0']
                text(d,58,34,'Checking the car against the original pictures',42,bold=True)
                text(d,60,109,f"{metric['labeled']:,} distinct pictures had measurable top, bottom and side edges.",26,MUTED)
                for x,title,val in [(81,'Released reader',old),(704,'Revised reader',new)]:
                    text(d,x,234,title,30,bold=True)
                    text(d,x,293,str(val),112,GREEN if title=='Revised reader' else INK,True)
                    text(d,x,440,'one-row errors',31)
                text(d,62,597,f"{metric['improved']} readings corrected. {metric['worse']} made worse among the measured pictures.",29)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Cannot encode the recorded camera comparison')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('linux_race','source','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.linux_race,a.source,a.output)

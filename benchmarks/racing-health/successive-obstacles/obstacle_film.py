"""Render the matched original cameras and the measured five-course score table."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent

FPS=20
INK='#182b25'
GREEN='#006b48'
MUTED='#4c6258'
PAPER='#f6f3e9'
FONTS=HERE.parents[2]/'site/fonts'


@lru_cache(maxsize=16)
def font(size,bold):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def text(draw,x,y,message,size,color=INK,bold=False):
    draw.text((x,y),message,font=font(size,bold),fill=color,anchor='lt')


class Camera:
    def __init__(self,root,name,role,*,course=None):
        self.folder=root/name/((course or name)+'-'+role)
        self.frames={}
        for row in (self.folder/'packets.jsonl').read_bytes().splitlines():
            packet=json.loads(row)
            for t,key in packet['frames']:
                self.frames[round(t*FPS)]=key

    @lru_cache(maxsize=18)
    def at(self,tick):
        with Image.open(self.folder/'pictures'/(self.frames[tick]+'.jpg')) as im:
            return im.convert('RGB').crop((64,64,576,576))


def move(choice):
    tool,params=choice
    if tool=='skip':
        return 'wait'
    if tool=='sequence':
        return ' then '.join('+'.join(k.replace('Arrow','').lower() for k in step['keys'])
                             for step in params['steps'] if step['keys']) or 'release keys'
    return params.get('key',tool)


def render(root,results,out):
    roads=results['roads'];e=roads['e']
    cams={k:[Camera(root,k,role) for role in ('release','trial')] for k in ('e','a')}
    evidence=json.loads((HERE/'encounter.json').read_bytes())
    first=e['first_live_change']
    assert first and first['release_image']==first['trial_image']
    crash=e['release']['native_crashes'][0]['frame']
    exact=first['frame']/20
    refill=roads['a']
    with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720',
                           '-framerate','20','-i','-','-an','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt',
                           'yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE) as proc:
        for frame in range(24*FPS):
            sec=frame/FPS
            image=Image.new('RGB',(1280,720),PAPER)
            draw=ImageDraw.Draw(image)
            if sec<18:
                if sec<5:
                    key='e';tick=first['frame'] if 1.5<=sec<4.3 else first['frame']+round((sec-(1.5 if sec<1.5 else 4.3))*12)
                    heading='Two obstacles, one health bar'
                    caption=f"Same picture at {exact:.2f} s. Released driver: {move(first['release'])}. Trial: {move(first['trial'])}."
                elif sec<14:
                    key='e';tick=crash+round((sec-10)*10)
                    heading='The approach to the first crash'
                    caption='The orange squares cost health. The green stripe earns points.'
                else:
                    key='a';tick=refill['trial']['native_crashes'][0]['frame']+round((sec-16.2)*12)
                    heading='What happened on the refill course?'
                    caption=f"The trial’s first result card reads {refill['trial']['cards'][0]['points']}. The released racer stays on the road."
                text(draw,52,24,heading,41,bold=True)
                text(draw,1030,37,f'Race {tick/20:.2f} s',24,MUTED)
                for j,(camera,label) in enumerate(zip(cams[key],('Released driver','Trial driver'))):
                    x=88+j*612
                    text(draw,x,89,label,26,GREEN if j else INK,True)
                    field=camera.at(tick)
                    if j==1 and 1.5<=sec<4.3:
                        field=field.copy()
                        overlay=ImageDraw.Draw(field)
                        for l,top,r,b in evidence['obstacles']:
                            overlay.rectangle((l*2-3,top*2-3,r*2+1,b*2+1),outline='#811c3b',width=3)
                    image.paste(field,(x,126))
                text(draw,88,667,caption,25)
            else:
                text(draw,60,42,'What happened on all five roads?',42,bold=True)
                text(draw,62,105,'Best pictured score and number of game overs.',24,MUTED)
                for x,label in [(63,'Course'),(490,'Released score'),(715,'Trial score'),(930,'Game overs')]:
                    text(draw,x,178,label,24,MUTED,True)
                for i,(n,title) in enumerate([('e','E · repeated crash'),('f','F · fresh'),('g','G · fresh'),('a','A · refill course'),('stock','Stock')]):
                    y=240+i*77;row=roads[n];r=row['release'];t=row['trial']
                    draw.line((60,y-16,1216,y-16),fill='#bcc7bb')
                    for x,v in [(63,title),(490,str(r['best'])),(715,str(t['best'])),(930,f"{r['game_overs']}  →  {t['game_overs']}")]:
                        text(draw,x,y,v,34,GREEN if x==715 and t['best']>r['best'] else INK,x!=63)
                text(draw,62,661,'E and F ran for two minutes. G ran for 45 seconds. A and stock ran for 30.',23,MUTED)
            proc.stdin.write(image.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('ffmpeg failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('races','result','output'):
        cli.add_argument(name,type=Path)
    a=cli.parse_args();render(a.races,json.loads(a.result.read_bytes()),a.output)

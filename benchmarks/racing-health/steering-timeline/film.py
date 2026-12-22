"""Render the diagnostic road and all four finishes from their original camera recordings."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / 'site/fonts'
FPS = 20
PAPER = '#f7f4eb'
INK = '#172822'
MUTED = '#4b5c54'
GREEN = '#006347'


@lru_cache(maxsize=24)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def label(draw, x, y, text, size, color=INK, bold=False):
    draw.text((x,y),text,font=font(size,bold),fill=color,anchor='lt')


class Camera:
    def __init__(self, folder):
        self.folder=folder
        self.ticks={}
        for line in (folder/'packets.jsonl').read_text().splitlines():
            packet=json.loads(line)
            for sec,key in packet['frames']:
                self.ticks[round(sec*FPS)]=key

    @lru_cache(maxsize=12)
    def picture(self,tick):
        with Image.open(self.folder/'pictures'/(self.ticks[tick]+'.jpg')) as im:
            return im.convert('RGB').crop((64,64,576,576))


def compact_choice(choice):
    tool,params=choice
    if tool=='skip':
        return 'Wait'
    if tool=='sequence':
        names = ', then '.join('+'.join(k.replace('Arrow','').lower() for k in s['keys'])
                               for s in params['steps'] if s['keys'])
        return (names or 'release keys').capitalize()
    return params.get('key',tool)


def film(folder, results, output):
    roads=results['roads']
    road=roads['a']
    cameras=[Camera(folder/('a-'+role)) for role in ('release','trial')]
    change=road['first_same_request_change']
    with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                           '-s','1280x720','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast',
                           '-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE) as enc:
        for i in range(20*FPS):
            t=i/FPS
            im=Image.new('RGB',(1280,720),PAPER)
            draw=ImageDraw.Draw(im)
            if t<16:
                tick=round(317+t*5) if t<3 else (round(332+(t-3)*10) if t<10 else min(596,round(402+(t-10)*36)))
                label(draw,54,24,'Back to the scoring stripe',42,bold=True)
                label(draw,1040,39,f'Race {tick/FPS:05.2f} s',24,MUTED)
                for j,(cam,name) in enumerate(zip(cameras,('Released driver','Return after refill'))):
                    x=89+j*612
                    label(draw,x,91,name,26,GREEN if j else INK,True)
                    im.paste(cam.picture(tick),(x,128))
                if tick<change['frame']:
                    note='Both leave the green stripe for the blue refill. Points stop on purple.'
                elif tick<370:
                    note=f"Same picture at {change['frame']/FPS:.2f} s. Released: {compact_choice(change['release'])}. Trial: {compact_choice(change['trial'])}."
                else:
                    a=road['at_refill']
                    gain=(a['release']['first_back']-a['trial']['first_back'])/FPS
                    note=f"The trial gets back on green {gain:.2f} seconds earlier." if gain>0 else 'Watch the stripe turn green when the car returns.'
                label(draw,90,668,note,26)
            else:
                label(draw,75,53,'What did the earlier return buy?',44,bold=True)
                label(draw,77,118,'The number on the scoreboard after each 30-second practice race.',24,MUTED)
                for x,title in [(77,'Course'),(641,'Released'),(865,'Trial'),(1040,'Change')]:
                    label(draw,x,211,title,25,MUTED,True)
                for j,(key,name) in enumerate([('a','A · the refill course'),('c','C · new course'),('d','D · new course'),('stock','Stock course')]):
                    y=262+j*84
                    draw.line((75,y-15,1205,y-15),fill='#bcc5bb',width=1)
                    pair=roads[key]
                    for x,value in [(77,name),(641,str(pair['release']['final'])),(865,str(pair['trial']['final'])),
                                    (1040,f"{pair['score_delta']:+d}" if pair['score_delta'] else '0')]:
                        label(draw,x,y,value,34,GREEN if x==1040 and pair['score_delta']>0 else INK,x!=77)
                label(draw,77,643,'Original game footage. Both drivers received the same four courses.',25,MUTED)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoder failed')


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('races','results','output'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    film(args.races,json.loads(args.results.read_bytes()),args.output)

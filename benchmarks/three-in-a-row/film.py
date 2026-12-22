"""Render the first eight game seconds of each matched pair from the organizer's JPEGs."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
from subprocess import PIPE, Popen

from PIL import Image, ImageDraw, ImageFont, ImageOps


def font(size, bold=False):
    for path in (('/System/Library/Fonts/Supplemental/Arial Bold.ttf' if bold else
                  '/System/Library/Fonts/Supplemental/Arial.ttf'),
                 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def samples(path):
    frames = json.loads((path/'pictures.json').read_bytes())
    return {round(t*20): (path/'pictures'/(key+'.jpg')) for f in frames for t,key in f['recent']}


@lru_cache(maxsize=96)
def scaled(path):
    with Image.open(path) as photo:
        return ImageOps.contain(photo.convert('RGB'), (590,511), Image.Resampling.LANCZOS)


def film(originals, output):
    title, label, small = font(33,True), font(21,True), font(19)
    panels = [('960 × 800','wide-offline-release','wide-player-1'),
              ('440 × 760','narrow-release','narrow-trial')]
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20',
           '-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',
           '-movflags','+faststart',str(output)]
    with Popen(cmd,stdin=PIPE) as proc:
        for size, left, right in panels:
            pair = [samples(originals/left),samples(originals/right)]
            for tick in range(1,161):
                im=Image.new('RGB',(1280,720),'#101c23')
                draw=ImageDraw.Draw(im)
                draw.text((34,19),'Can the contest agent play tic-tac-toe?',font=title,fill='#eef4f5')
                draw.text((35,64),f'Original game against its computer opponent   /   {size}   /   {tick/20:.2f} game seconds',font=small,fill='#b1c5cd')
                for i, readings in enumerate(pair):
                    x=30+620*i
                    draw.text((x+8,105),('Released notebook','Candidate')[i],font=label,fill=('#c1cbd0','#68dbcf')[i])
                    photo=scaled(readings[tick])
                    im.paste(photo,(x+(600-photo.width)//2,142+(511-photo.height)//2))
                draw.line((640,109,640,651),fill='#38525c',width=1)
                draw.text((38,667),'Every picture came from the contest camera. Both players received the same rules and starting screen.',font=small,fill='#c1d0d5')
                proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('output',type=Path)
    args=cli.parse_args()
    film(args.originals,args.output)

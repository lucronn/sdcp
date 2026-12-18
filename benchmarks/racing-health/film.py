"""Render and verify the first ten game seconds from original organizer observations."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


def face(size, bold=False):
    choices = (('/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf')
               if bold else ('/System/Library/Fonts/Supplemental/Arial.ttf','DejaVuSans.ttf'))
    for font in choices:
        try:
            return ImageFont.truetype(font,size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def render(root, bench, out):
    sys.path.insert(0,str(bench))
    from road_pixels import track_image
    arms = ('base','variant')
    logs = {}
    for name in arms:
        with gzip.open(root/name/'turns.jsonl.gz','rt') as f:
            logs[name] = {v['frame']:v for v in map(json.loads,f)}
    width,height = 1080,652
    bg,white,dim = '#15191d','#f0f2f0','#b2bdc1'
    h1,h2,small = face(33,True),face(23,True),face(18)
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s',f'{width}x{height}','-r','5','-i','-','-an','-c:v','libx264','-crf','18',
           '-r','25','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    records = []
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        try:
            for frame in range(12,212,4):
                canvas=Image.new('RGB',(width,height),bg)
                draw=ImageDraw.Draw(canvas)
                draw.text((29,16),'What a full-health car does at the first obstacle',font=h1,fill=white)
                draw.text((30,61),'Off Line  /  public practice',font=small,fill=dim)
                draw.text((1051,61),f'{frame/20:.1f} game seconds',anchor='ra',font=small,fill=dim)
                row=[]
                for j,(name,title) in enumerate(zip(arms,('Original driver','Full-health trial'))):
                    x=30+j*525
                    value=logs[name][frame]
                    data=(root/name/'opening'/f'{frame:05d}.jpg').read_bytes()
                    digest=hashlib.sha256(data).hexdigest()
                    assert digest==value['image_sha256']
                    row.append(digest)
                    board=track_image(data)
                    assert board is not None
                    canvas.paste(board.resize((459,459),Image.Resampling.NEAREST),(x,134))
                    draw.text((x,98),title,font=h2,fill=white)
                    stripe={'green':'On stripe','purple':'Off stripe'}.get(value['race_line'],'Stripe unreadable')
                    mark={'green':'#94db91','purple':'#ccabff'}.get(value['race_line'],dim)
                    draw.text((x,607),f'Score  {value["race_score"]}',font=h2,fill=white)
                    draw.text((x+459,609),stripe,font=small,fill=mark,anchor='ra')
                records.append(row)
                enc.stdin.write(canvas.tobytes())
        finally:
            enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Film encoder failed')
    return {'first_frame':12,'last_frame':208,'source_fps':5,'seconds':10,'source_sha256':records}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('races','benchmarks','mp4','manifest'):
        ap.add_argument(k,type=Path)
    a=ap.parse_args()
    a.manifest.write_text(json.dumps(render(a.races,a.benchmarks.resolve(),a.mp4),indent=2)+'\n')

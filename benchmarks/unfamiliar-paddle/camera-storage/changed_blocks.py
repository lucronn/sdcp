"""Check the JPEG block-change map against independently decoded original RGB pictures."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from native import build

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'moving-lanes/transfer/decision-clock'))
from film import text, PAPER, BASE, TRIAL


def groups(jpeg):
    """Return independently coded 16 x 16 units of a supported canonical scan."""
    if not jpeg or not jpeg.startswith(b'\xff\xd8') or not jpeg.endswith(b'\xff\xd9'):
        return None
    pos=2
    geometry=None
    restart=None
    while pos+4 <= len(jpeg) and jpeg[pos]==255:
        marker=jpeg[pos+1]
        length=int.from_bytes(jpeg[pos+2:pos+4],'big')
        if length<2 or pos+length+2>len(jpeg):
            return None
        segment=jpeg[pos+4:pos+length+2]
        pos+=length+2
        if marker==0xc0 and len(segment)==15:
            height,width=struct.unpack('>HH',segment[1:5])
            if segment[0]==8 and segment[5]==3 and segment[7::3]==bytes((0x22,0x11,0x11)):
                geometry=(width,height)
        if marker==0xdd:
            restart=int.from_bytes(segment,'big')
        if marker==0xda:
            if geometry is None or restart!=1 or len(segment)!=10 or segment[0]!=3:
                return None
            scan=jpeg[pos:-2]
            separators=re.findall(rb'\xff([\xd0-\xd7])',scan)
            if any(m[0]!=0xd0+(i%8) for i,m in enumerate(separators)):
                return None
            blocks=re.split(rb'\xff[\xd0-\xd7]',scan)
            width,height=geometry
            if len(blocks)!=((width+15)//16)*((height+15)//16):
                return None
            return jpeg[:pos],geometry,blocks
    return None


def refresh(previous,current,shape):
    h,w=shape
    if not previous or not current or previous[:2]!=current[:2] or current[1]!=(w,h):
        return np.ones(shape,dtype=bool)
    changed=np.fromiter((a!=b for a,b in zip(previous[2],current[2],strict=True)),dtype=bool)
    tiles=changed.reshape((h+15)//16,(w+15)//16)
    area=np.repeat(np.repeat(tiles,16,axis=0),16,axis=1)[:h,:w]
    # JPEG's interpolated chroma can change the neighboring source pixel.
    wide=area.copy()
    wide[:,1:] |= area[:,:-1]
    wide[:,:-1] |= area[:,1:]
    result=wide.copy()
    result[1:] |= wide[:-1]
    result[:-1] |= wide[1:]
    return result


def panel(image,area,label,frame,skipped):
    page=Image.new('RGB',(1280,720),PAPER)
    draw=ImageDraw.Draw(page)
    text(draw,42,27,'Which parts of the picture changed?',43,bold=True)
    text(draw,43,88,label+'   ·   '+f'{frame/20:.2f} s',25)
    text(draw,42,143,'Original camera',25,BASE,True)
    text(draw,658,143,'Pixels marked for refresh',25,TRIAL,True)
    # The original camera and the colored portion on the right use the same bytes.
    altered=np.where(area[...,None],image,np.array((19,27,32),dtype=np.uint8))
    for x,rgb in ((42,image),(658,altered)):
        pic=Image.fromarray(rgb).resize((565,467),Image.Resampling.LANCZOS)
        page.paste(pic,(x,184))
    text(draw,42,673,'Dark areas on the right can reuse the preceding picture.',20)
    text(draw,865,668,f'{skipped:.0%} of pixels reused',25,TRIAL,True)
    return page


def evaluate(game,start,count,codec,write,label):
    rows=json.loads((game/'pictures.json').read_bytes())
    pictures={round(t*20):k for row in rows for t,k in row['recent']}
    previous=old_rgb=None
    observations=[]
    for frame in range(start,start+count):
        key=pictures[frame]
        jpeg=(game/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(jpeg).hexdigest()==key
        canonical=codec(jpeg,'-restart','1B')
        current=groups(canonical) if canonical and codec(canonical,'-optimize')==jpeg else None
        with Image.open(BytesIO(jpeg)) as im:
            rgb=np.asarray(im.convert('RGB'))
        if old_rgb is not None:
            area=refresh(previous,current,rgb.shape[:2])
            changed=np.any(rgb!=old_rgb,axis=2)
            missed=int(np.count_nonzero(changed & ~area))
            observations.append(dict(frame=frame,jpeg=key,marked=int(area.sum()),changed=int(changed.sum()),missed=missed))
            if missed:
                raise ValueError(f'{missed} changed pixels outside refreshed area at frame {frame}')
            if write:
                write(panel(rgb,area,label,frame,1-area.mean()))
        previous,old_rgb=current,rgb
    pixels=rgb.shape[0]*rgb.shape[1]
    return dict(first=start,last=start+count-1,pairs=len(observations),pixels_per_picture=pixels,
                reused_fraction=1-sum(r['marked'] for r in observations)/(pixels*len(observations)),
                missed_pixels=sum(r['missed'] for r in observations),observations=observations)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('mac','linux','results'):
        p.add_argument(name,type=Path)
    p.add_argument('--film',type=Path)
    args=p.parse_args()
    codec=build()
    command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s','1280x720','-r','20','-i','-','-an','-c:v','libx264','-crf','18',
             '-pix_fmt','yuv420p','-movflags','+faststart']
    proc=None
    if args.film:
        args.film.parent.mkdir(parents=True,exist_ok=True)
        proc=subprocess.Popen([*command,str(args.film)],stdin=subprocess.PIPE)
    try:
        write=(lambda image:proc.stdin.write(image.tobytes())) if proc else None
        result={'mac':evaluate(args.mac,1,200,codec,write,'Start of the Mac game'),
                'linux':evaluate(args.linux,4952,200,codec,write,'The Linux river decision')}
        args.results.write_text(json.dumps(result,indent=2)+'\n')
    finally:
        if proc:
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError('Could not encode the original camera comparison')


if __name__=='__main__':
    main()

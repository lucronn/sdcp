"""Make a time-aligned comparison from the original organizer cameras."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

from assess import GRIDS, cells

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[1]/'site/fonts'


def font(name,size):
    return ImageFont.truetype(str(FONTS/name),size)


def track(folder):
    timeline={}
    for packet in json.loads((folder/'pictures.json').read_bytes()):
        for seconds,key in packet['recent']:
            timeline[round(seconds*20)]=key
    return sorted(timeline),timeline,folder


def camera(track,frame):
    frames,photos,folder=track
    number=frames[max(0,bisect_right(frames,frame)-1)]
    key=photos[number]
    raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
    assert sha256(raw).hexdigest()==key
    return Image.open(BytesIO(raw)).convert('RGB'),cells(raw,GRIDS['full_window'])


def film(root,output,report):
    data=json.loads(report.read_bytes())
    release=track(root/'full-release')
    trial=track(root/'window-trial')
    result=data['adjusted_full']['trial']
    assert result['last']['frame'] <= trial[0][-1]
    title=font('dm-sans-bold.ttf',38)
    name=font('dm-sans-bold.ttf',25)
    normal=font('dm-sans.ttf',20)
    mono=font('barlow-semibold.ttf',24)
    with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
               '-s','1200x750','-r','10','-i','-','-an','-c:v','libx264','-crf','19','-preset','fast',
               '-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE) as enc:
        for tick in range(160):
            # 12 seconds at double speed, followed by four seconds showing the last observed state.
            frame=min(trial[0][-1],(tick+1)*4) if tick<120 else trial[0][-1]
            canvas=Image.new('RGB',(1200,750),'#f6f5ed')
            d=ImageDraw.Draw(canvas)
            d.text((30,17),'Can it play Reversi from the screen?',font=title,fill='#172c25')
            subtitle='Same game, same opening. Both players have the full board in view.'
            d.text((31,68),subtitle,font=normal,fill='#38544a')
            label='2× replay' if tick<120 else 'Last camera frame'
            d.text((1168,68),f'{label}   {frame/20:.2f} s',anchor='rt',font=normal,fill='#38544a')
            for i,(tr,heading) in enumerate(((release,'Released contest player'),(trial,'Revised board reader'))):
                left=30+588*i
                im,board=camera(tr,frame)
                pic=ImageOps.contain(im,(558,511),Image.Resampling.LANCZOS)
                d.text((left,111),heading,font=name,fill='#172c25')
                d.rectangle((left,151,left+557,662),fill='#333c39')
                canvas.paste(pic,(left+(558-pic.width)//2,151+(511-pic.height)//2))
                d.text((left,680),f"Black {board.count('B')}    White {board.count('W')}",font=mono,fill='#172c25')
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for arg in ('root','output','report'):
        cli.add_argument(arg,type=Path)
    args=cli.parse_args()
    film(args.root,args.output,args.report)

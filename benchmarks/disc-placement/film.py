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


def camera(track,frame,grid=GRIDS['full_window']):
    frames,photos,folder=track
    number=frames[max(0,bisect_right(frames,frame)-1)]
    key=photos[number]
    raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
    assert sha256(raw).hexdigest()==key
    return Image.open(BytesIO(raw)).convert('RGB'),cells(raw,grid)


def film(root,output,report,fixed_depth=False,lookahead=False):
    data=json.loads(report.read_bytes())
    labels=('Released contest player','Revised board reader')
    final_label='Terminal board'
    if fixed_depth or lookahead:
        release,trial=track(root/'release'),track(root/'trial')
        result=data['trial']
        grid=result.get('review_grid', GRIDS['development'])
        heading='A second Reversi opponent'
        subtitle='Same opening. The computer playing white searches eight moves ahead.'
        speed=2
        end_frame=result['last']['frame'] if result['terminal'] else trial[0][-1]
        if lookahead:
            heading='What changes when black looks further ahead?'
            subtitle='Same opponent, opening and game clock. Both players are black.'
            labels=('Previous practice player','Deeper search')
            if data['release']['terminal']:
                end_frame=max(end_frame,data['release']['last']['frame'])
                final_label='Both games ended'
        playing_ticks=(end_frame+2*speed-1)//(2*speed)
        total_ticks=playing_ticks+30
    else:
        release,trial=track(root/'full-release'),track(root/'window-trial')
        result=data['adjusted_full']['trial']
        grid=GRIDS['full_window']
        heading='Can it play Reversi from the screen?'
        subtitle='Same game, same opening. Both players have the full board in view.'
        speed,playing_ticks,total_ticks=2,120,160
        end_frame=trial[0][-1]
    assert result['last']['frame'] <= trial[0][-1]
    title=font('dm-sans-bold.ttf',38)
    name=font('dm-sans-bold.ttf',25)
    normal=font('dm-sans.ttf',20)
    mono=font('barlow-semibold.ttf',24)
    with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
               '-s','1200x750','-r','10','-i','-','-an','-c:v','libx264','-crf','19','-preset','fast',
               '-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE) as enc:
        for tick in range(total_ticks):
            frame=min(end_frame,(tick+1)*2*speed) if tick<playing_ticks else end_frame
            canvas=Image.new('RGB',(1200,750),'#f6f5ed')
            d=ImageDraw.Draw(canvas)
            d.text((30,17),heading,font=title,fill='#172c25')
            d.text((31,68),subtitle,font=normal,fill='#38544a')
            label=f'{speed}× replay' if tick<playing_ticks else 'Last camera frame'
            if (fixed_depth or lookahead) and result['terminal'] and tick>=playing_ticks:
                label=final_label
            d.text((1168,68),f'{label}   {frame/20:.2f} s',anchor='rt',font=normal,fill='#38544a')
            for i,(tr,entrant) in enumerate(zip((release,trial),labels)):
                left=30+588*i
                im,board=camera(tr,frame,grid)
                if fixed_depth or lookahead:
                    gx,gy,pitch=grid
                    im=im.crop((gx-18,gy-18,gx+8*pitch+18,gy+8*pitch+18))
                pic=ImageOps.contain(im,(558,511),Image.Resampling.LANCZOS)
                d.text((left,111),entrant,font=name,fill='#172c25')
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
    cli.add_argument('--fixed-depth',action='store_true',help='Use the second-opponent camera and scorecard')
    cli.add_argument('--lookahead',action='store_true',help='Compare the two practice planners on the same board')
    args=cli.parse_args()
    film(args.root,args.output,args.report,args.fixed_depth,args.lookahead)

"""Render the original paired Mac frames around the first different steering request."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw
from figure import HERE, font


def control(turn):
    if turn['tool']=='skip':return 'Wait'
    if turn['tool']!='sequence':return str(turn['params'].get('key',turn['tool']))
    steps=[(p['keys'][0].removeprefix('Arrow') if p['keys'] else 'Wait') for p in turn['params']['steps']
           if p['duration_frames']>0]
    return ' then '.join(steps) or 'Wait'


def make(root):
    pairing=json.loads((HERE/'results.json').read_bytes())['pairs']['mac']
    fork=pairing['first_different_request']
    assert fork and fork['matching_picture'] and fork['matching_pending_program']
    at=fork['frame']
    inputs=[]
    for role in ('installed','candidate'):
        folder=root/('mac-'+role)
        packets=[json.loads(s) for s in (folder/'packets.jsonl').read_bytes().splitlines()]
        frames={round(t*20):h for p in packets for t,h in p['frames']}
        turns={r['frame']:r for r in map(json.loads,(folder/'turns.jsonl').read_bytes().splitlines())}
        pics=folder/'pictures' if (folder/'pictures').is_dir() else root/'pictures'
        inputs.append((frames,turns,pics))
    final=min(max(frames) for frames,_,_ in inputs)
    ticks=list(range(max(4,at-12),at))+[at]*10+list(range(at+1,min(at+55,final)+1))
    first_lead=pairing['first_score_difference'][0]
    if first_lead>ticks[-1]+12:
        ticks.extend(range(first_lead-12,first_lead+1))
        ticks.extend([first_lead]*10)
        ticks.extend(range(first_lead+1,min(first_lead+12,final)+1))
    ticks.extend([final]*23)
    W,H=864,528
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}',
         '-r','10','-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(HERE/'refill-race.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as pipe:
        for tick in ticks:
            img=Image.new('RGB',(W,H),'#102029');pen=ImageDraw.Draw(img)
            pen.text((16,8),'Off Line   /   two players on the same track',font=font(23,True),fill='#eff3f0')
            pen.text((16,42),f'Game time  {tick/20:.2f} s',font=font(18),fill='#b4c8cb')
            if tick==at:pen.text((459,40),'Both players see the same picture',font=font(17,True),fill='#ffce70')
            elif tick==first_lead:pen.text((459,40),'First visible point of difference',font=font(17,True),fill='#ffce70')
            elif tick==final:pen.text((459,40),'Final recorded scores',font=font(17,True),fill='#ffce70')
            for i,(frames,turns,pics) in enumerate(inputs):
                x=16+i*428; last=tick-tick%4; turn=turns[last]
                pen.text((x,77),('Installed player','Next-refill trial')[i],font=font(19,True),fill='#eff3f0')
                if turn['race_score'] is not None:
                    pen.text((x+249,77),str(turn['race_score'])+' points',font=font(18,True),fill='#eff3f0')
                with Image.open(BytesIO((pics/(frames[tick]+'.jpg')).read_bytes())) as original:
                    board=original.crop((64,64,576,576)).resize((386,386),Image.Resampling.LANCZOS)
                img.paste(board,(x,105))
                pen.text((x,498),'Requested   '+control(turn),font=font(16),fill='#eff3f0')
            pipe.stdin.write(img.tobytes())
        pipe.stdin.close()
        if pipe.wait():raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('recordings',type=Path,help='Directory containing the extracted races')
    make(p.parse_args().recordings)

"""Replay one original editor change at 10x slower than its two measured display receipts."""
import io
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / 'site/fonts'
WIDTH, HEIGHT = 1280, 720
PAPER, INK, MUTED, GREEN, RUST = '#f5f3ed', '#182822', '#53625b', '#167453', '#99532b'


def render(output):
    report = json.loads((HERE/'results.json').read_bytes())
    warm_repeat = json.loads((HERE/'reversed.json').read_bytes())['summary']['warm']
    row = next(r for r in report['rows'] if not r['warm'] and r['selection_ms'] == 200 and r['edit']=='append')
    earlier, revised = (row[m]['visible_ack_ms'] for m in ('earlier','revised'))
    box = row['earlier']['evidence']['context_bounds']
    x, y, w, h = box
    source = HERE.parent/'first-changed-text/source-pairs.zip'
    with ZipFile(source) as archive:
        name = 'holdout/'+row['trial']+'-'+row['edit']
        pictures = []
        for side in ('before','after'):
            with Image.open(io.BytesIO(archive.read(name+'-'+side+'.png'))) as original:
                region = original.convert('RGB').crop((x,y,x+w,y+h))
                pictures.append(region.resize((w*4,h*4),Image.Resampling.NEAREST))
    font_cache = {}
    def write(d, pos, line, size, *, bold=False, color=INK):
        key=(size,bold)
        if key not in font_cache:
            font_cache[key]=ImageFont.truetype(str(FONT/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)
        d.text(pos,line,font=font_cache[key],fill=color,anchor='lt')
    cmd = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s','1280x720','-r','24','-i','-','-c:v','libx264','-preset','fast','-crf','19',
           '-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as ff:
        for n in range(12*24):
            t=n/24
            elapsed=(t-2)*100
            frame=Image.new('RGB',(WIDTH,HEIGHT),PAPER);d=ImageDraw.Draw(frame)
            write(d,(74,48),'When did the same edit become readable?',48,bold=True)
            write(d,(76,116),'Cold start  ·  Original Linux editor pixels  ·  Local Chrome replay at 10× slow motion',25,color=MUTED)
            d.rounded_rectangle((75,185,1205,350),radius=12,fill='white',outline='#c7cec8',width=2)
            image=pictures[int(elapsed>=0)]
            frame.paste(image,(110,218))
            for i,(label,ms,color) in enumerate([('Earlier reader',earlier,RUST),('Prepared reader',revised,GREEN)]):
                top = 404+i*93
                write(d,(76,top),label,26,bold=True)
                d.rounded_rectangle((337,top+3,903,top+31),radius=6,fill='#dee3dc')
                scale=max(earlier,revised)*1.04
                width=round(566*max(0,min(ms,elapsed))/scale)
                if width:
                    d.rounded_rectangle((337,top+3,337+width,top+31),radius=5,fill=color)
                if elapsed>=ms:
                    write(d,(930,top),'Read in '+str(round(ms))+' ms',26,color=color,bold=True)
            if elapsed<0:
                note='In this pair, the owner took 200 ms to select the area.'
            elif elapsed<max(earlier,revised):
                note='The last letter appears. The clock starts at that publication.'
            elif t < 9:
                note='Both returned the same words and the same two crops.'
            elif t < 10.25:
                cold=report['summary']['cold']
                note=f"Across 30 cold pairs, the median fell from {cold['earlier']['median_ms']:.0f} to {cold['revised']['median_ms']:.0f} ms."
            else:
                before,after=(warm_repeat[k]['p95_ms'] for k in ('earlier','revised'))
                note=f"In the warm repeat, the 95th percentile rose from {before:.0f} to {after:.0f} ms."
            write(d,(76,624),note,29,bold=True)
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    render(Path(sys.argv[1]))

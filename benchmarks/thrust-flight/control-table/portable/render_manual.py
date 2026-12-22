"""Make a chaptered comparison from the original Linux flight cameras."""
import argparse
from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat
from play import HERE, read
sys.path.insert(0,str(HERE.parent))
from film_tables import Camera, key_history, font

DARK = '#172738'
PAPER = '#f6f3eb'
QUIET = '#476076'
ACCENT = '#126457'
PANEL = (568,426)
LEFT = (44,668)
TOP = 141


def label(draw,x,y,value,size,color=DARK,bold=False):
    draw.text((x,y),value,font=font(size,bold),fill=color,anchor='lt')


def render(root,results,out):
    sources = {}
    for name in ('author','device'):
        sources[name] = []
        for role in ('release','trial'):
            folder=root/name/(name+'-'+role)
            events=key_history(folder)
            sources[name].append((Camera(folder),events,[e[0] for e in events],results['courses'][name][role]))
    samples=[]
    args=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','20',
          '-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',out]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for frame in range(480):
            canvas=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(canvas)
            if frame<360:
                name='author' if frame<180 else 'device'
                local=frame%180
                tick=4+local*4
                title,caption=(("Flying from the author’s manual","The keyboard line lists Space first for upward thrust.")
                               if name=='author' else ("One table, three devices","The controller row says B. The keyboard row says ↑ to climb."))
                label(d,44,19,title,38,bold=True)
                label(d,44,72,caption,23,QUIET)
                label(d,1005,29,'Game %.2f s  ·  4×'%(tick/20),23)
                images=[]
                for i,(cam,events,positions,row) in enumerate(sources[name]):
                    x=LEFT[i]
                    label(d,x,107,('Released pilot','Manual reader')[i],24,ACCENT if i else DARK,True)
                    key=cam.photos[tick]
                    canvas.paste(cam.show(key,None,PANEL),(x,TOP))
                    images.append(key)
                    count=sum(p['attempt']==1 and p['after']['frame']<=tick for p in row['passages'])
                    label(d,x,592,f'{count} first-flight gate'+('' if count==1 else 's'),29,bold=True)
                    idx=bisect_right(positions,tick)-1
                    receipt='No keyboard input yet'
                    if idx>=0:
                        accepted,tool,key=events[idx]
                        verb={'key_down':'Hold','key_up':'Release','press_key':'Press'}.get(tool,tool)
                        receipt=f'{verb} {key} at {accepted/20:.2f} s'
                    label(d,x,638,receipt,22,QUIET)
                if local==103:
                    samples.append(dict(frame=frame,name=name,tick=tick,images=images))
            else:
                label(d,48,34,'What happened in 45 seconds?',43,bold=True)
                label(d,51,100,'First-flight gates and best pictured score. Each row compares the same course.',25,QUIET)
                for x,v in [(55,'Instructions'),(564,'Released pilot'),(925,'Manual reader')]:
                    label(d,x,195,v,27,QUIET,True)
                for idx,(name,title) in enumerate([('author','Author’s instructions'),('device','Three-device table'),('prose','Original sentences')]):
                    y=276+idx*92
                    d.line((52,y-26,1223,y-26),fill='#bfcbc9',width=2)
                    label(d,55,y,title,31)
                    for i,role in enumerate(('release','trial')):
                        row=results['courses'][name][role]
                        num=row['first_flight_gates']
                        label(d,(564,925)[i],y,f"{num} gates · {row['best']} pts",29,ACCENT if i else DARK,True)
                stock=results['stock']
                count=sum(g['matching_controls'] for g in stock['games'].values())
                label(d,52,609,f'The four stock games matched on {count} of 596 scheduled controls.',26)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise ValueError('Video encoding failed')
    for entry in samples:
        data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(entry['frame']/20),'-i',out,
                 '-frames:v','1','-f','image2pipe','-vcodec','png','-'])
        with Image.open(BytesIO(data)) as frame:
            for i,key in enumerate(entry['images']):
                cam=sources[entry['name']][i][0]
                panel=frame.convert('RGB').crop((LEFT[i],TOP,LEFT[i]+PANEL[0],TOP+PANEL[1]))
                assert max(ImageStat.Stat(ImageChops.difference(panel,cam.show(key,None,PANEL))).mean)<8
    return samples


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('games',type=Path);cli.add_argument('output',type=Path)
    a=cli.parse_args()
    samples=render(a.games,read(HERE/'results.json'),a.output)
    (HERE/'film.json').write_text(json.dumps(dict(seconds=24,frames=480,samples=samples),indent=2)+'\n')

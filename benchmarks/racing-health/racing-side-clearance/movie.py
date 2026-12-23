"""Film the one-pixel clearance measurement and the fresh four-road outcome."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera,FPS,INK,MUTED,PAPER,text


def read(path):
    return json.loads(path.read_bytes())


def render(root, output):
    q=read(HERE/'qualification.json')
    report=read(HERE/'primary.json')
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    group='primary-repeat' if 'open6' in repeats.get('primary',()) else 'primary'
    cams={r:Camera(root/group/'open6'/('open6-'+r)) for r in ('release','trial')}
    measured=read(HERE.parent/'opening-right-tick/pictured-paths.json')
    assert cams['release'].frames[96]==measured['image']
    x,y=measured['programs']['control']['centers'][3]
    y-=round(8*measured['scroll_speed'])
    image=cams['release'].at(96,512)
    zooms=[]
    for width in (8,9):
        patch=image.crop((2*(x-17),2*(y-17),2*(x+18),2*(y+18))).resize((350,350),Image.Resampling.NEAREST)
        draw=ImageDraw.Draw(patch)
        draw.rectangle(((17-width)*10,90,(18+width)*10-1,259),outline='#007567' if width==8 else '#b42537',width=4)
        zooms.append(patch)
    arguments=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
               '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(arguments,stdin=subprocess.PIPE) as enc:
        for frame in range(28*FPS):
            im=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(im)
            if frame<8*FPS:
                text(d,45,25,'How close is too close?',46,bold=True)
                text(d,46,99,'Same obstacle. Same turn. Zoomed in on the last planned position.',27,MUTED)
                for i,(title,note) in enumerate((('Original car width','0 orange pixels inside'),('One extra pixel per side','7 orange pixels inside'))):
                    xx=78+i*615;text(d,xx,169,title,31,bold=True)
                    im.paste(zooms[i],(xx,230));text(d,xx,611,note,27,bold=True)
                text(d,46,673,'Both views come from the participant camera at 4.80 s on road 669952.',22,MUTED)
            elif frame<18*FPS:
                tick=84+(frame-8*FPS)//3
                text(d,46,27,'What did the new driver do?',43,bold=True)
                text(d,46,94,f'Road 669952 at {tick/FPS:.2f} seconds. Recorded cameras at one-third speed.',26,MUTED)
                for i,(role,title) in enumerate((('release','Selected release at registration'),('trial','Extra side clearance'))):
                    xx=74+i*610
                    text(d,xx,161,title,28,bold=True)
                    im.paste(cams[role].at(tick,410),(xx,216))
                    row=report['roads']['open6'][role]
                    text(d,xx,649,f"{row['best']} best life   /   {row['crashes']} crashes",25,bold=True)
            else:
                text(d,46,28,'Four roads, two drivers',43,bold=True)
                text(d,47,98,'Best single-life score and crashes in two minutes.',27,MUTED)
                for xx,title in ((49,'Road'),(540,'Previous'),(885,'Extra clearance')):
                    text(d,xx,170,title,27,bold=True)
                for i,(road,title) in enumerate((('open6','669952'),('holdout4','680443'),('fresh5','518136'),('o','467903'))):
                    yrow=239+i*61;text(d,49,yrow,title,28)
                    for xx,role in ((540,'release'),(885,'trial')):
                        row=report['roads'][road][role]
                        text(d,xx,yrow,f"{row['best']} / {row['crashes']}",28,bold=True)
                a=report['roads']['open6']
                def first(role):
                    r=a[role]; end=(r['crash_frames']+[2400])[0]/FPS
                    return f"{(r['cards']+[r['final']])[0]} points at {end:.2f} s"
                text(d,49,519,'First life on 669952',25,bold=True)
                text(d,49,564,f"{first('release')} previously. {first('trial')} with the extra pixel.",25)
                caption='I selected the new notebook.' if q['passed'] else 'The previous notebook stays selected.'
                text(d,49,655,caption,26,bold=True)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Movie encoding failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();render(a.root,a.output)

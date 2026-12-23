"""Render the three repeated approaches and an independently measured one-reply race."""
import argparse
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw
from trace import HERE, HEALTH, read
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def render(root,original,dest):
    data=read(HERE/'results.json')
    choices=read(HERE/'choices.json')
    cases=data['cases']
    # Prefer the first-life test with the largest difference in survival time.
    eligible={k:r for k,r in cases.items() if r.get('target_life')==1 and r['eligible']}
    name,row=max(eligible.items(),key=lambda item:(abs(item[1]['end']-item[1]['original_end']),-item[1]['frame']))
    attempt,case=name.split('-',1)
    selected=Camera(original)
    changed=Camera(root/attempt/case/'z3-player')
    life_cameras=[choices['targets'][s]['frame'] for s in ('life1','life2','life3')]
    original_end=row['original_end']
    section_start=original_end-3*FPS
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
          '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',dest]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for t in range(30*FPS):
            img=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(img)
            if t<9*FPS:
                text(d,40,29,'The same road caught the racer three times',44,bold=True)
                text(d,42,105,'Three lives from one race, aligned at the same stretch of road.',26,MUTED)
                for i,ref in enumerate(life_cameras):
                    x=44+410*i
                    tick=ref-2*FPS+t
                    text(d,x,173,f'Life {i+1}   /   {tick/FPS:.2f} s',25,bold=True)
                    img.paste(selected.at(tick,365),(x,230))
                    text(d,x,629,f"Crash score   {data['original']['cards'][i]}",24)
            elif t<21*FPS:
                text(d,42,28,'Change just one steering reply',45,bold=True)
                text(d,43,103,f"Same course, same notebook. One reply changed at {row['frame']/FPS:.2f} seconds.",26,MUTED)
                tick=section_start+t-9*FPS
                for x,cam,label in ((95,selected,'Selected notebook'),(700,changed,'One reply changed')):
                    text(d,x,163,label,27,bold=True)
                    img.paste(cam.at(tick,416),(x,215))
                text(d,95,657,f'Race clock   {tick/FPS:.2f} s',23,MUTED)
                text(d,700,657,f"First-life score   {row['original_points']} → {row['points']}",24,GREEN,True)
            else:
                text(d,43,31,'One change, three separate races',45,bold=True)
                text(d,44,113,'Each race changed the same steering choice on a different life.',26,MUTED)
                for x,title in ((53,'Changed life'),(390,'Original score'),(815,'Changed score')):
                    text(d,x,217,title,29,bold=True)
                for i,name in enumerate(('life1','life2','life3')):
                    results=[val for k,val in cases.items() if k.split('-',1)[1]==name and val['eligible']]
                    y=300+i*84
                    text(d,54,y,str(i+1),34,bold=True)
                    text(d,391,y,str(data['original']['cards'][i]),35)
                    text(d,815,y,str(results[-1]['points']) if results else 'Unverified',35)
                text(d,49,626,'Two minutes per race. Scores are read from the game camera.',24,MUTED)
            encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg could not encode the original camera comparison')
    print('Side by side:',attempt,case)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','original','dest'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.root.resolve(),a.original.resolve(),a.dest.resolve())

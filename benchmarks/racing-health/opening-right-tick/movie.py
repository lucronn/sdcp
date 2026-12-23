"""Compare the participant cameras and photographed life scores for the registered turn."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera,FPS,INK,MUTED,PAPER,text

CASES=(('control','Right, as released'),('coast','Remove the turn'),('left','Reverse the turn'))


def render(root,output):
    report=json.loads((HERE/'results.json').read_bytes())
    results=report['conclusions']
    assert all(results[c]['eligible'] for c,_ in CASES)
    cams={}
    for case,_ in CASES:
        group='repeat' if 'repeat/'+case in report['attempts'] else 'first'
        cams[case]=Camera(root/group/case/'open6-player')
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),'-i','-',
          '-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as enc:
        for frame in range(26*FPS):
            im=Image.new('RGB',(1280,720),PAPER)
            d=ImageDraw.Draw(im)
            if frame < 7*FPS:
                text(d,44,28,'One road. Twenty-one crashes.',46,bold=True)
                text(d,46,99,'At 4.80 seconds the racer asked for 50 ms of right steering.',28,MUTED)
                crop=cams['control'].at(96,512).crop((140,264,324,482)).resize((370,436),Image.Resampling.NEAREST)
                im.paste(crop,(65,186))
                text(d,505,208,'The green stripe earns points.',29,bold=True)
                text(d,505,278,'Orange squares take health.',29)
                text(d,505,342,'Blue squares restore it.',29)
                text(d,505,448,'I changed one tick, then let each',28,bold=True)
                text(d,505,490,'driver choose every later move.',28,bold=True)
                text(d,45,663,'Same notebook, road, starting state and camera history.',23,MUTED)
            elif frame < 18*FPS:
                tick=89+(frame-7*FPS)//4
                text(d,44,27,'Three live races, one changed tick',42,bold=True)
                text(d,46,94,f'Race clock {tick/FPS:.2f} s. Recorded participant cameras at quarter speed.',26,MUTED)
                for i,(case,title) in enumerate(CASES):
                    x=40+i*414
                    text(d,x,153,title,29,bold=True)
                    im.paste(cams[case].at(tick,373),(x,207))
                    row=results[case]
                    text(d,x,616,f"First life   {row['first_life']} points",25,bold=True)
                    text(d,x,660,f"Ended at {row['first_end']/FPS:.2f} s",22,MUTED)
            else:
                text(d,44,26,'Did the change keep the car alive?',42,bold=True)
                text(d,46,94,'First-life score and time, then the full two-minute record.',26,MUTED)
                for x,title in ((48,'Turn'),(450,'First life'),(808,'Best life'),(1070,'Crashes')):
                    text(d,x,188,title,26,bold=True)
                for i,(case,title) in enumerate(CASES):
                    row=results[case];y=277+i*80
                    for x,label in ((48,title),(450,f"{row['first_life']} pts / {row['first_end']/FPS:.2f} s"),
                                    (808,str(row['best'])),(1070,str(row['crashes']))):
                        text(d,x,y,label,28,bold=(x==48))
                text(d,47,626,'599 decisions and 2,396 pictures per race.',27,bold=True)
                text(d,47,672,'The course-specific changes were used only in these practice runs.',21,MUTED)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Movie encoding failed')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();render(a.root,a.output)

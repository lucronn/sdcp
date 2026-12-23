"""Render the twelve measured races, including the complete four-way road 518136 comparison."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
HEALTH=HERE.parent
ROLES=('release','trial')
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from film import Camera,FPS,MUTED,PAPER,text


def read(path):
    return json.loads(path.read_bytes())


def render(root,output):
    result=read(HERE/'results.json')
    repeats=read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else []
    def run(road,mode,role):
        case=road+'-'+mode
        group='repeat' if case in repeats else 'first'
        row=result['attempts'][group+'/'+case][role]
        return root/group/case/(case+'-'+role),row['race']
    cameras={}
    for mode in ('control','exchange'):
        for role in ROLES:
            folder,row=run('fresh5',mode,role)
            cameras[mode,role]=Camera(folder),row
    target=read(HERE/'choices.json')['fresh5']
    stamp=target['frame']
    picture=cameras['control','release'][0]
    assert picture.frames[stamp]==target['picture']
    crop=picture.at(stamp,512).crop((199,326,338,455)).resize((405,376),Image.Resampling.NEAREST)
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
             '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for frame in range(27*FPS):
            img=Image.new('RGB',(1280,720),PAPER)
            draw=ImageDraw.Draw(img)
            if frame<6*FPS:
                text(draw,45,24,'What did one steering reply cost?',45,bold=True)
                text(draw,47,96,'Road 518136. Both drivers saw this picture at 78.40 seconds.',26,MUTED)
                img.paste(crop,(66,190))
                text(draw,524,211,'Released driver',29,bold=True)
                text(draw,526,264,'Sent no new keys.',27)
                text(draw,524,355,'Driver with the new car reader',29,bold=True)
                text(draw,526,408,'Waited 50 ms, then pressed up for 150 ms.',27)
                text(draw,48,644,'I exchanged that reply and let each driver choose every later move.',26,MUTED)
            elif frame<18*FPS:
                tick=1748+(frame-6*FPS)//2
                text(draw,46,24,'Same two drivers. Four complete races.',39,bold=True)
                text(draw,48,87,f'Race clock {tick/FPS:.2f} s. All four cameras run at half speed.',23,MUTED)
                for j,(role,title) in enumerate((('release','Released driver'),('trial','New car reader'))):
                    x=47+j*627
                    text(draw,x,143,title,29,bold=True)
                    for i,mode in enumerate(('control','exchange')):
                        cam,row=cameras[mode,role];y=193+244*i
                        img.paste(cam.at(tick,205),(x,y))
                        text(draw,x+222,y+21,'Own reply' if mode=='control' else 'Exchanged reply',23,bold=True)
                        active=(role=='trial') == (mode=='control')
                        text(draw,x+222,y+72,'150 ms up' if active else 'No new keys',23)
                        n=len(row['crash_frames'])
                        text(draw,x+222,y+122,f"{row['best']} pts / {n} crash"+('' if n==1 else 'es'),21,MUTED)
            else:
                text(draw,45,24,'Best life and crashes on all three roads',41,bold=True)
                text(draw,47,94,'Each exchanged run changed one reply. Both untouched runs are shown.',24,MUTED)
                xs=(51,497,794,1057)
                for x,title in zip(xs,('Driver and reply','518136','O','680443')):
                    text(draw,x,178,title,26,bold=True)
                for i,(role,mode,title) in enumerate((('release','control','Released driver, own reply'),
                    ('release','exchange','Released driver, exchanged'),('trial','control','New reader, own reply'),
                    ('trial','exchange','New reader, exchanged'))):
                    y=253+76*i;text(draw,xs[0],y,title,24)
                    for j,road in enumerate(('fresh5','o','holdout4'),1):
                        _,r=run(road,mode,role)
                        text(draw,xs[j],y,f"{r['best']} / {len(r['crash_frames'])}",27,bold=True)
                text(draw,51,627,'Each cell shows points / crashes from a two-minute Linux practice race.',24,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Movie encoding failed')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path);cli.add_argument('output',type=Path)
    args=cli.parse_args();render(args.root,args.output)

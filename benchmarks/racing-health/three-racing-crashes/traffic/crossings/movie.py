"""Show the original road cameras at the two steering decisions and their full outcomes."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parents[2]
sys.path.insert(0, str(HEALTH/'last-clear-turn'))
from film import Camera, FPS, MUTED, PAPER, text


def render(roads, output):
    report=json.loads((HERE/'primary.json').read_bytes())['roads']
    origins={n:row['frame'] for n,row in json.loads((HERE/'camera.json').read_bytes()).items()}
    if 'v' in roads:
        report.update(json.loads((HERE/'regression.json').read_bytes())['roads'])
        origins['v']=json.loads((HERE/'v-camera.json').read_bytes())['camera']['first_different_request']
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
         '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for name,root in roads.items():
            cams=[Camera(root/(name+'-'+role)) for role in ('release','trial')]
            origin=origins[name]
            title={'z3':'Two obstacles cover the scoring stripe','t':'The second obstacle leaves a gap',
                   'v':'The road where the racer lost one point'}[name]
            description={'z3':'On Z3 the car has to leave the stripe to clear either of the next two squares.',
                         't':'On T the car can pass the second square while still earning points.',
                         'v':'At 105.80 seconds the previous racer waited, then moved up. The revised racer steered left.'}[name]
            for tick in range(origin-2*FPS,origin+8*FPS):
                img=Image.new('RGB',(1280,720),PAPER)
                d=ImageDraw.Draw(img)
                text(d,42,33,title,44,bold=True)
                text(d,44,101,description,25,MUTED)
                for i,(role,cam) in enumerate(zip(('release','trial'),cams,strict=True)):
                    x=93+i*615
                    text(d,x,155,('Selected racer','Revised racer')[i],28,bold=True)
                    img.paste(cam.at(tick,406),(x,203))
                    row=report[name][role]
                    text(d,x,635,f"{row['best']} points   /   {row['crashes']} crashes",25)
                text(d,43,693,f'{name.upper()}     {tick/FPS:.2f} s of 120 s     /     Scores are the best life in the full run.',18,MUTED)
                enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Could not encode the two racing cameras')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('first',type=Path,help='Path to the Z3 pair, or to V for the single-road film.')
    p.add_argument('t',type=Path,nargs='?',help='Path to T for the two-road film.')
    p.add_argument('output',type=Path)
    args=p.parse_args()
    render({'z3':args.first,'t':args.t} if args.t else {'v':args.first},args.output)

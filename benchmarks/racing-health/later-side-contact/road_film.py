"""Show the two trial groups and the largest fresh-road score change."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def read(name):
    return json.loads((HERE/name).read_bytes())


def render(root, output):
    groups = {g: read(g+'.json') for g in ('primary', 'unseen')}
    seeds = read('roads.json')
    repeats = read('repeats.json') if (HERE/'repeats.json').exists() else {}
    fresh = groups['unseen']['roads']
    example = max(fresh, key=lambda n: abs(fresh[n]['trial']['best']-fresh[n]['release']['best']))
    def pair(group,name):
        folder = root/(group+'-repeat' if name in repeats.get(group,[]) else group)/name
        return [Camera(folder/(name+'-'+role)) for role in ('release','trial')]
    cameras = [pair('primary','open6'), pair('unseen',example)]
    crashes = fresh[example]['release']['crash_frames']
    scene = crashes[0] if crashes else groups['unseen']['comparisons'][example]['first_different_picture'] or 100
    common = cameras[1][0].frames.keys() & cameras[1][1].frames.keys()
    starts = [tick for tick in common if all(t in common for t in range(tick,tick+80))]
    start = min(starts, key=lambda tick: abs(tick-(scene-20)))
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
           '-i','-','-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for n in range(32*FPS):
            canvas = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(canvas)
            if n < 16*FPS:
                j = int(n >= 8*FPS)
                g,name = ('unseen',example) if j else ('primary','open6')
                tick = (start if j else 67) + (n%(8*FPS))//2
                title = 'The largest score change on a fresh road' if j else 'Does the turn buy the car any time?'
                text(d,44,28,title,45,bold=True)
                text(d,46,103,f'Road {seeds[g][name]}     |     Half speed     |     Race clock {tick/FPS:.2f} s',27,MUTED)
                for i,(cam,role,label) in enumerate(zip(cameras[j],('release','trial'),('Released driver','First-contact driver'))):
                    x = 136 + 596*i
                    text(d,x,176,label,29,bold=True)
                    canvas.paste(cam.at(tick,365),(x,224))
                    row=groups[g]['roads'][name][role]
                    count = row['crashes']
                    text(d,x,623,f"{row['best']} points   /   {count} " + ('crash' if count == 1 else 'crashes'),27,
                         GREEN if row['crashes']==0 else INK,True)
            else:
                g='primary' if n<22*FPS else 'unseen'
                title='Four familiar roads' if g=='primary' else 'Eight roads neither notebook had played'
                text(d,44,28,title,44,bold=True)
                text(d,46,98,'Each cell shows the best score in one life and the number of crashes.',25,MUTED)
                for x,label in ((60,'Road'),(446,'Released driver'),(861,'First-contact driver')):
                    text(d,x,165,label,25,MUTED,True)
                for i,(name,seed) in enumerate(seeds[g].items()):
                    y=224 + i*(78 if g=='primary' else 48)
                    text(d,60,y,str(seed),26,bold=True)
                    for x,role in ((446,'release'),(861,'trial')):
                        r=groups[g]['roads'][name][role]
                        text(d,x,y,f"{r['best']}   /   {r['crashes']}",26,INK,True)
                totals=groups[g]['totals']
                text(d,60,647,'Total',25,MUTED,True)
                for x,role in ((446,'release'),(861,'trial')):
                    r=totals[role]
                    text(d,x,647,f"{r['best']:,}   /   {r['crashes']}",26,GREEN,True)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Movie encoding failed')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    render(args.root,args.output)

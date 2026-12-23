"""Render the four keypresses, their two recorded races and the independent eight-road result."""
import argparse
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text
from pair import read


def render(root, output):
    seeds = read(HERE/'courses.json')
    groups = {g: read(HERE/(g+'.json')) for g in seeds}
    choices = read(HERE/'first-choices.json')
    repeats = read(HERE/'repeats.json') if (HERE/'repeats.json').exists() else {}
    name = 'extra6'
    first = choices[name]
    roles = ('release','trial')
    keys = {r: [k[0].removeprefix('Arrow') if k else 'Wait' for k in first['drivers'][r]['keys']] for r in roles}
    assert first['frame'] == 384 and keys == {'release':['Right','Right','Right','Wait'], 'trial':['Wait','Right','Right','Right']}
    fresh = groups['unseen']['roads']
    example = max(fresh, key=lambda n: abs(fresh[n]['trial']['best']-fresh[n]['release']['best']))

    def scene(group, road, tick):
        batch = group+'-repeat' if road in repeats.get(group,[]) else group
        cams = [Camera(root/batch/road/(road+'-'+r)) for r in roles]
        common = cams[0].frames.keys() & cams[1].frames.keys()
        starts = [t for t in common if all(t+i in common for i in range(80))]
        return group, road, cams, min(starts, key=lambda t: abs(t-(tick-16)))

    def event(group, road):
        rows = groups[group]['roads'][road]
        crashes = [t for row in rows.values() for t in row['crash_frames']]
        return min(crashes) if crashes else groups[group]['comparisons'][road]['first_different_picture'] or 120

    scenes = [scene('primary',name,first['frame']), scene('primary',name,event('primary',name)),
              scene('unseen',example,event('unseen',example))]
    titles = ['The same three steps to the right', 'Later on the same road', 'The largest score change on a new road']
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
               '-i','-','-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(32*FPS):
            canvas = Image.new('RGB',(1280,720),PAPER)
            draw = ImageDraw.Draw(canvas)
            panel = frame//(8*FPS)
            if panel < 3:
                group, road, cameras, start = scenes[panel]
                tick = start + frame%(8*FPS)//2
                text(draw,46,30,titles[panel],46,bold=True)
                detail = 'Each key slot lasts 50 ms' if panel == 0 else 'Best pictured score in one life'
                text(draw,48,107,f"Road {seeds[group][road]}     /     {tick/FPS:.2f} s     /     Half speed     /     {detail}",25,MUTED)
                for i,(r,cam,label) in enumerate(zip(roles,cameras,('Released driver','Timing-only driver'))):
                    x = 99 + 600*i
                    text(draw,x,173,label,29,bold=True)
                    canvas.paste(cam.at(tick,395),(x,220))
                    if panel == 0:
                        for j,key in enumerate(keys[r]):
                            left = x + j*101
                            draw.rounded_rectangle((left,637,left+92,683),radius=6,fill='#e8e6dc' if key=='Wait' else '#d8eade')
                            text(draw,left+12,648,key,22,INK,True)
                    else:
                        row = groups[group]['roads'][road][r]
                        count = row['crashes']
                        text(draw,x,642,f"{row['best']} points   /   {count} crash"+('' if count==1 else 'es'),28,GREEN if not count else INK,True)
            else:
                text(draw,48,32,'Twenty roads, forty two-minute races',46,bold=True)
                text(draw,50,109,'Every score comes from the recorded game screen.',25,MUTED)
                for x,label in ((58,'Roads'),(472,'Released driver'),(856,'Timing-only driver')):
                    text(draw,x,211,label,29,MUTED,True)
                for i,(group,label) in enumerate((('primary','12 familiar'),('unseen','8 new'))):
                    y = 316 + 140*i
                    text(draw,58,y,label,33,bold=True)
                    for x,role in zip((472,856),roles):
                        row = groups[group]['totals'][role]
                        text(draw,x,y,f"{row['best']:,} points",33,bold=True)
                        count = row['crashes']
                        text(draw,x,y+51,f"{count} crash"+('' if count==1 else 'es'),25,MUTED)
                text(draw,58,651,'The current contest release remains selected.',25,MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Encoder failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.recordings, args.output)

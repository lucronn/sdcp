"""Build a side-by-side replay from the photographed game clocks on both entrants."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def render(root, output):
    courses = json.loads((HERE / 'courses.json').read_bytes())
    groups = {g:json.loads((HERE / (g+'.json')).read_bytes()) for g in courses}
    repeats_file = HERE / 'repeats.json'
    repeats = json.loads(repeats_file.read_bytes()) if repeats_file.is_file() else {}
    fresh = groups['unseen']['roads']
    key = max(fresh, key=lambda n: abs(fresh[n]['trial']['best'] - fresh[n]['release']['best']))
    scenes = []
    for group, name in [('primary','open6'), ('unseen',key)]:
        pair = groups[group]['roads'][name]
        attempt = group + '-repeat' if name in repeats.get(group,[]) else group
        folder = root / attempt / name
        cameras = [Camera(folder / (name + '-' + role)) for role in ('release','trial')]
        choice = groups[group]['comparisons'][name]
        crashes = sorted(set(pair['release']['crash_frames']) ^ set(pair['trial']['crash_frames']))
        event = crashes[0] if crashes else choice['first_different_picture'] or 100
        common = cameras[0].frames.keys() & cameras[1].frames.keys()
        starts = [t for t in common if all(k in common for k in range(t,t+8*FPS))]
        start = min(starts, key=lambda t: abs(t - max(1,event - 5*FPS)))
        scenes.append((courses[group][name], cameras, start, pair))
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
               '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i in range(24 * FPS):
            canvas = Image.new('RGB', (1280,720), PAPER)
            draw = ImageDraw.Draw(canvas)
            scene = i // (8 * FPS)
            if scene < 2:
                seed, cameras, start, pair = scenes[scene]
                tick = start + i % (8 * FPS)
                title = 'The road with 21 crashes' if scene == 0 else 'The biggest score change on a new road'
                text(draw,44,26,title,45,bold=True)
                text(draw,46,101,f'Road {seed}   /   Race clock {tick / FPS:.2f} s   /   Original speed',26,MUTED)
                for j,(role,label) in enumerate([('release','Released driver'),('trial','Wider turn, same direction')]):
                    x = 105 + 610*j
                    text(draw,x,164,label,29,bold=True)
                    canvas.paste(cameras[j].at(tick,395),(x,211))
                    row = pair[role]
                    count = row['crashes']
                    text(draw,x,631,f"{row['best']} points  ·  {count} crash" + ('' if count==1 else 'es'),28,
                         GREEN if count == 0 else INK,True)
            else:
                text(draw,44,32,'21 roads. Two minutes per driver.',48,bold=True)
                text(draw,47,103,'Score is the best pictured score in one life on each road.',26,MUTED)
                for x,v in [(54,'Roads'),(470,'Released driver'),(855,'Wider turn')]:
                    text(draw,x,212,v,29,MUTED,True)
                for j,(group,label) in enumerate([('primary','13 familiar'),('unseen','8 new')]):
                    y = 308 + 143*j
                    text(draw,54,y,label,34,bold=True)
                    for x,role in [(470,'release'),(855,'trial')]:
                        r = groups[group]['totals'][role]
                        text(draw,x,y,f"{r['best']:,} points",32,bold=True)
                        text(draw,x,y+52,f"{r['crashes']} crashes",27,MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    render(args.folder.resolve(), args.output.resolve())

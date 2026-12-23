"""Show the real camera maps, the best single-reply rescue and the production pairs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, MUTED, PAPER, text


def first_life_end(row):
    return row['crash_frames'][0] if row['crash_frames'] else 2400


def native_start(cameras, desired, ticks):
    frames = set.intersection(*(set(camera.frames) for camera in cameras))
    return min((n for n in frames if all(n+k in frames for k in range(ticks))), key=lambda n: abs(n-desired))


def render(root, dest):
    report = json.loads((HERE / 'results.json').read_bytes())
    probes, roads = report['diagnostics'], report['roads']
    # Prefer the longest first life, then the latest substituted response.
    applied = [n for n, row in probes.items() if n != 'control' and row['complete']
               and row['matches_prefix'] and row['matches_substitution'] and row['queue_matches']]
    case = max(applied, key=lambda n: (first_life_end(probes[n]), probes[n]['request']))
    compared = {'single': ([probes['control'],probes[case]],
                           [Camera(root/n/'s-player') for n in ('control',case)]),
                'general': ([roads['s']['release'],roads['s']['trial']],
                            [Camera(root/'s'/('s-'+role)) for role in ('release','trial')])}
    starts = {}
    for role, duration in (('single',10),('general',8)):
        rows, cameras = compared[role]
        starts[role] = native_start(cameras,first_life_end(rows[0])-3*FPS,duration*FPS)
    with Image.open(HERE / 'road-marks.png') as source:
        opening = source.convert('RGB')
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
               '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',
               '-movflags','+faststart',str(dest)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(32*FPS):
            if frame < 6*FPS:
                encoder.stdin.write(opening.tobytes())
                continue
            image = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(image)
            if frame < 24*FPS:
                single = frame < 16*FPS
                group = 'single' if single else 'general'
                rows, cameras = compared[group]
                tick = starts[group]+frame-(6 if single else 16)*FPS
                changed = probes[case]['request']/FPS
                titles = ('Original 84-point first life',f'One reply changed at {changed:.2f} s') if single else ('Released driver','Solid-object reader')
                heading = 'Change one steering reply' if single else 'Apply the square check for the whole race'
                text(d,42,28,heading,44,bold=True)
                text(d,44,99,'Road S. Both cameras show the same moment in two full practice races.',25,MUTED)
                for x,title,row,cam in zip((82,700),titles,rows,cameras,strict=True):
                    text(d,x,156,title,27,bold=True)
                    image.paste(cam.at(tick,407),(x,217))
                    crash_word = 'crash' if row['crashes'] == 1 else 'crashes'
                    caption = (f"{row['first_life']} points in the first life" if single else
                               f"{row['best']} best   /   {row['crashes']} {crash_word}")
                    text(d,x,641,caption,24)
                text(d,49,683,f'Race clock  {tick/FPS:.2f} s',21,MUTED)
            else:
                text(d,45,32,'What happened in the full races?',45,bold=True)
                text(d,46,111,'Best score in one life  /  crashes',27,MUTED)
                for x,title in ((53,'Practice road'),(425,'Released driver'),(839,'Solid-object reader')):
                    text(d,x,211,title,29,bold=True)
                for i,(name,label) in enumerate((('s','S'),('t','T'),('stock','Standard'),('y','Y  ·  new'))):
                    y=297+i*74
                    text(d,53,y,label,32,bold=True)
                    for x,role in ((425,'release'),(839,'trial')):
                        row=roads[name][role]
                        text(d,x,y,f"{row['best']}  /  {row['crashes']}",32)
                text(d,53,653,'Each driver got two minutes per road, or 30 seconds on standard.',24,MUTED)
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('The comparison movie could not be encoded')
    print('Single-response example:', case)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('movie',type=Path)
    a=p.parse_args()
    render(a.root.resolve(),a.movie.resolve())

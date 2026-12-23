"""Render matching camera frames on the original game clock and the seven score pairs."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'successive-obstacles'))
from obstacle_film import Camera, FPS, GREEN, INK, MUTED, PAPER, text

ROADS = ['f','g','e','a','stock','k','l']


def make(root, output):
    report = json.loads((HERE/'results.json').read_bytes())
    roads = report['roads']
    events = [('f','trial'), ('k','trial')]
    # Show a recorded crash on an unused road when either driver has one.
    for road in ('k','l'):
        for role in ('trial','release'):
            if roads[road][role]['crash_frames']:
                events[1] = (road, role)
                break
        else:
            continue
        break
    pairs = {road: [Camera(root,road,role) for role in ('release','trial')] for road,_ in events}
    args = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
            '-i','-','-an','-c:v','libx264','-crf','18','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in range(22*FPS):
            canvas = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(canvas)
            if frame < 14*FPS:
                index, offset = divmod(frame, 7*FPS)
                road, role = events[index]
                a, b = (roads[road][key] for key in ('release','trial'))
                crash = roads[road][role]['crash_frames']
                impact = crash[-1] if not index else (crash[0] if crash else None)
                start = impact - 66 if impact else a['camera_frames'] - 7*FPS + 1
                tick = max(1, min(a['camera_frames'], start + offset))
                text(d,58,24,'The trial crashes again on road F' if not index else 'First attempts on an unseen road',42,bold=True)
                text(d,978,42,f'Road {road.upper()}   {tick/20:.2f} s',24,MUTED)
                for x,cam,title in zip((65,704),pairs[road],('Released driver','Trial driver')):
                    text(d,x,94,title,26,bold=True)
                    canvas.paste(cam.at(tick),(x,135))
                text(d,63,664,'Green earns points. Orange costs health. Both cameras run on the same game clock.',24,MUTED)
            else:
                text(d,64,26,'What happened on all seven roads?',42,bold=True)
                text(d,65,91,'Best score in a single life. Each pair drove the same course for the same time.',24,MUTED)
                for x,label in ((66,'Practice road'),(530,'Best score: current → trial'),(955,'Crashes: current → trial')):
                    text(d,x,161,label,24,MUTED,True)
                names = ['F · original crash road','G','E','A · refill road','Stock','K · unseen','L · unseen']
                for i,(road,label) in enumerate(zip(ROADS,names)):
                    y = 224+i*62
                    a,b = (roads[road][key] for key in ('release','trial'))
                    d.line((64,y-14,1210,y-14),fill='#c1ccbf')
                    text(d,66,y,label,28)
                    text(d,532,y,f"{a['best']} → {b['best']}",30,GREEN if b['best']>a['best'] else INK,True)
                    text(d,958,y,f"{a['crashes']} → {b['crashes']}",30,bold=True)
                text(d,66,676,'Off Line  ·  Linux practice  ·  Road E missed one decision on the released driver.',21,MUTED)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('ffmpeg could not finish the comparison')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    a = cli.parse_args()
    make(a.root,a.output)

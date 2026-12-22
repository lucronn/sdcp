"""Render two actual race cameras alongside the route each planner projected."""
import argparse
import subprocess

from PIL import Image, ImageDraw
from race_pair import STUDY, read
from obstacle_film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def plot(camera, trace, role):
    picture = camera.at(trace['frame']).copy()
    draw = ImageDraw.Draw(picture)
    points = trace[role]
    coords = [(2*p['x'], 2*p['y']) for p in points]
    draw.line(coords, fill='#075c4c', width=4)
    for (x,y), p in zip(coords, points, strict=True):
        draw.ellipse((x-3,y-3,x+3,y+3), fill='#982049' if p['orange'] else '#075c4c')
    return picture


def scene(root, output):
    roads = read(STUDY/'results.json')['roads']
    trace = read(STUDY/'paths.json')['e']
    crash = roads['e']['release']['native_crashes'][0]['frame']
    cameras = {name: {r: Camera(root,name,r) for r in ('release','trial')} for name in ('e','h','a')}
    plans = {role: plot(cameras['e']['release'],trace,role) for role in ('release','trial')}
    with subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
                           '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','18','-preset','fast',
                           '-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE) as proc:
        for frame in range(24*FPS):
            t = frame/FPS
            canvas = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 18:
                if t < 6:
                    name = 'e'
                    tick = trace['frame']
                    title = 'One picture. Two routes.'
                    caption = '26 projected positions. A red dot means the car would clip an orange obstacle.'
                elif t < 12.5:
                    name = 'e'
                    tick = crash + round((t-9.5)*16)
                    title = 'The first crash on the problem road'
                    caption = 'Original race cameras. Green earns points. Orange costs health.'
                elif t < 15.5:
                    name = 'h'
                    row = roads[name]
                    tick = row['release']['native_crashes'][0]['frame'] + round((t-14.15)*16)
                    title = 'A second road, chosen before the test'
                    caption = f"Over two minutes, crashes went from {row['release']['game_overs']} to {row['trial']['game_overs']}."
                else:
                    name = 'a'
                    tick = 590 + min(6,round((t-17.6)*20))
                    title = 'What did that cost on the refill road?'
                    row = roads[name]
                    caption = f"The released driver reached {row['release']['best']} in 30 seconds. The trial reached {row['trial']['best']}."
                text(d,51,25,title,39,bold=True)
                text(d,1010,37,f'Race {tick/20:.2f} s',25,MUTED)
                for j,role in enumerate(('release','trial')):
                    x = 88+j*612
                    label = ('Released driver','One-contact trial')[j]
                    text(d,x,88,label,25,GREEN if j else INK,True)
                    canvas.paste(plans[role] if t<6 else cameras[name][role].at(tick),(x,126))
                text(d,74,664,caption,24)
            else:
                text(d,62,35,'Five roads, ten first attempts',44,bold=True)
                text(d,64,105,'Best score visible in each game. Crashes counted separately.',25,MUTED)
                for x,label in [(65,'Road'),(485,'Released score'),(725,'Trial score'),(930,'Crashes')]:
                    text(d,x,183,label,24,MUTED,True)
                for i,(name,title) in enumerate([('e','E · repeated crashes'),('a','A · refill road'),
                                                ('h','H · new road'),('j','J · new road'),('stock','Stock')]):
                    y = 246+i*75
                    r,s = [roads[name][role] for role in ('release','trial')]
                    d.line((62,y-15,1216,y-15),fill='#bcc7bb')
                    for x,val in [(65,title),(485,str(r['best'])),(725,str(s['best'])),
                                  (930,f"{r['game_overs']}  →  {s['game_overs']}")]:
                        color = GREEN if x==725 and s['best']>r['best'] else INK
                        text(d,x,y,val,33,color,x!=65)
                text(d,64,662,'E and H ran for two minutes. J ran for 45 seconds. A and stock ran for 30.',22,MUTED)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Video encoding failed')


if __name__=='__main__':
    from pathlib import Path
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    scene(args.races,args.output)

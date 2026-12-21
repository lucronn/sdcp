"""Render the side-by-side from original pictures, with the game clocks visible."""
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile

from PIL import Image, ImageDraw, ImageFont

from photos import ARCHIVE, FIRST_VISIT, HERE
from score import read


FONTS = HERE.parents[2]/'site/fonts'
INK, WHITE, MUTED = '#111923', '#f3f0e6', '#b5c3ce'
GOLD, GREEN, RULE = '#f7c370', '#82e1c8', '#3a4b5a'


@lru_cache(maxsize=24)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def text(draw, xy, value, size, color=WHITE, bold=False):
    draw.text(xy,value,font=font(size,bold),fill=color,anchor='lt')


def clock(seconds):
    return f'{int(seconds)//60}:{seconds%60:04.1f}'


def panel(canvas, draw, x, row, picture, label, accent):
    text(draw,(x,158),label,23,accent,True)
    text(draw,(x+461,160),clock(row['seconds']),20,MUTED)
    # Both cameras use the same fixed rectangle of the maze, even after their paths diverge.
    w,h = picture.size
    tile = min(w/30,h/22)
    left,top = (w-30*tile)/2,(h-20*tile)/2
    box = tuple(round(v) for v in (left+5*tile,top+2*tile,left+23*tile,top+12*tile))
    screen = picture.crop(box).resize((580,322),Image.Resampling.LANCZOS)
    canvas.paste(screen,(x,202))
    draw.rectangle((x,202,x+580,524),outline=RULE,width=1)
    charge, food = row['hud']['battery'],row['hud']['nutrients']
    text(draw,(x,550),f'{charge} charge',31,accent,True)
    text(draw,(x+225,555),f'Food   {food}',22)


def render():
    readings = read(HERE/'pictures.json')
    results = read(HERE/'results.json')['games']
    old,new = results['selected'],results['candidate']
    with tarfile.open(ARCHIVE) as archive:
        @lru_cache(maxsize=48)
        def picture(digest):
            with Image.open(BytesIO(archive.extractfile(digest+'.jpg').read())) as source:
                return source.convert('RGB')

        def scene(frame):
            canvas = Image.new('RGB',(1280,720),INK)
            draw = ImageDraw.Draw(canvas)
            if frame < 50:
                i = min(2,frame//16)
                left, right = FIRST_VISIT[i], 2352+i*8
                cases = ['control_camera','candidate']
                labels = ['First visit','Second visit']
                title = 'Three flowers repeat their opening moves.'
                sub = 'The yellow box is the player. Watch the pink flowers as it takes a different path.'
                foot = 'The player saves the cells it actually saw on the first visit.'
            elif frame < 85:
                left=right=2368
                cases = ['control_camera','candidate']
                labels = ['Installed player  ·  Left','Trial  ·  Right']
                title = 'Same picture. Five moves of charge.'
                sub = 'After 591 matching turns, the two players choose different arrows.'
                foot = 'The earlier pictures put a flower five moves away if the trial heads right.'
            elif frame < 145:
                left=right=2368+4*min(10,(frame-85)//5)
                cases = ['control_camera','candidate']
                labels = ['Installed player','Trial']
                title = 'Two seconds later'
                sub = 'Both clocks advance together. Each new game picture is held on screen for half a second.'
                foot = 'The trial checks the moving flowers against the same point on its first visit.'
            elif frame < 190:
                left=right=2408
                cases = ['control_camera','candidate']
                labels = ['Installed player  ·  Depleted','Trial  ·  Flower caught']
                title = 'The trial catches a flower on its last move.'
                sub = 'Both pictures are from the same instant in their separate runs.'
                foot = 'A catch takes the trial from one unit of charge to eleven.'
            else:
                left,right=2408,2472
                cases = ['control_camera','candidate']
                labels = ['Installed player  ·  End of attempt','Trial  ·  Second flower']
                title = f"Ten-minute best score   {old['best_score']} → {new['best_score']}"
                sub = f"Highest floor   {old['highest_confirmed_floor']} → {new['highest_confirmed_floor']}     ·     Floor-seven depletions   {old['floor_seven_depletions']} → {new['floor_seven_depletions']}"
                foot = 'The trial caught another flower at 2:03.6. This attempt ended on floor seven.'
            text(draw,(40,35),title,43,bold=True)
            text(draw,(42,102),sub,24,MUTED)
            draw.line((40,142,1240,142),fill=RULE,width=2)
            for x,case,step,label,color in zip((40,660),cases,(left,right),labels,(GOLD,GREEN)):
                row = readings[case][str(step)]
                panel(canvas,draw,x,row,picture(row['sha256']),label,color)
            draw.line((40,610,1240,610),fill=RULE,width=2)
            text(draw,(42,642),foot,24)
            return canvas

        film = HERE/'the-flower-on-the-last-move.mp4'
        command = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                   '-s','1280x720','-r','10','-i','-','-an','-c:v','libx264','-crf','18',
                   '-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(film)]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            for i in range(245):
                shot = scene(i)
                if i == 146:
                    shot.save(HERE/'one-move-left.jpg',quality=91)
                encoder.stdin.write(shot.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('Film encoding failed')


if __name__ == '__main__':
    render()

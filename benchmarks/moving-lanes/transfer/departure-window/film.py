"""Render real camera crops, the hidden columns and a separately scored visible example."""
from functools import lru_cache
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'decision-clock'))
from film import camera, text

BG, INK, MUTED, YES, NO, UNKNOWN = '#142128','#edf5ec','#b7c6bf','#89dfb8','#79afe8','#534c4c'
ROLES = ('release','trial')


@lru_cache(maxsize=12)
def raster(directory, key):
    data = (directory/(key+'.jpg')).read_bytes()
    if sha256(data).hexdigest() != key:
        raise ValueError('Original camera bytes changed')
    with Image.open(BytesIO(data)) as im:
        return im.convert('RGB')


def page(title, subtitle):
    im = Image.new('RGB',(1280,720),BG)
    draw = ImageDraw.Draw(im)
    text(draw,46,34,title,44,INK,True)
    text(draw,48,104,subtitle,25,MUTED)
    return im,draw


def squares(draw, x, y, size, width, foreground, background):
    for i in range(width):
        color = YES if foreground>>i & 1 else NO if background>>i & 1 else UNKNOWN
        draw.rectangle((x+i*size,y,x+(i+1)*size-2,y+size-2), fill=color)


def river(im,draw,source,tick,x,title):
    directory,keys,_ = source
    picture = raster(directory,keys[tick]).crop((158,8,362,142)).resize((559,367),Image.Resampling.NEAREST)
    text(draw,x,167,title,27,INK,True)
    im.paste(picture,(x,219))


def historical(source,observation,tick,freeze):
    first = min(observation['hidden'])
    flags = lambda values: sum(1<<(i-first) for i in values)
    im,d = page('Where does the log end?', 'Original practice camera  /  June')
    river(im,d,source,1140,47,'0.4 seconds earlier')
    river(im,d,source,tick,670,f'Current picture    {tick/20:.2f} s')
    if freeze:
        text(d,48,622,'Columns under the frog',24)
        squares(d,349,618,23,len(observation['hidden']),flags(observation['foreground']),flags(observation['background']))
        text(d,797,622,'16 supported   ·   2 unknown',24)
        text(d,48,675,'Four earlier pictures lined up with the visible parts of the log.',22,MUTED)
    else:
        text(d,48,627,'The frog moves across the log and covers its right edge.',25)
    return im


def main(root, output, scorecard=None):
    older = camera(root/'history/cameras/trial')
    observation = json.loads((HERE/'strip-june.json').read_bytes())
    if output.suffix == '.png':
        historical(older,observation,1148,True).save(output)
        return
    stats = json.loads((HERE/'strips.json').read_bytes())
    scores = json.loads((HERE/'results.json').read_bytes())
    masks = json.loads(gzip.decompress((HERE/'strips.windows.json.gz').read_bytes()))
    # Choose the first original boundary, irrespective of either reader's answer.
    course,test = next((name,row) for name,rows in masks.items() for row in rows
                       if row['actual'] not in (0,(1<<row['width'])-1))
    selected = camera(root/course/'cameras/release')
    assert selected[1][test['frame']] == test['jpeg']
    def withheld(reveal):
        im,d = page('Can we check the answer?', course.title()+'  /  A visible strip was covered before measurement.')
        original = raster(selected[0],test['jpeg'])
        width = test['width']
        # The registered game uses the same native 920 × 760 court; locate the
        # crop with the already calibrated strip reader, just as in the study.
        from moving_lanes import PaintedCourt, half_image
        packets = json.loads((root/course/'cameras/release/pictures.json').read_bytes())
        directory = selected[0]
        for p in packets:
            load = lambda k: half_image((directory/(k+'.jpg')).read_bytes())
            court = PaintedCourt.calibrate(load(p['recent'][0][1]),load(p['image']))
            if court is not None:
                break
        left = 2*(court.bounds[0]+test['left'])
        y = 2*(court.bounds[1]+int(court.ys[test['row']]))
        box = (left-48,y-34,left+2*width+48,y+34)
        shown = original.crop(box)
        if not reveal:
            ImageDraw.Draw(shown).rectangle((48,0,48+2*width-1,67),fill=UNKNOWN)
        im.paste(shown.resize((660,340),Image.Resampling.NEAREST),(49,196))
        text(d,752,206,'Earlier pictures report',25,INK,True)
        squares(d,753,260,24,width,test['foreground'],test['background'])
        text(d,752,344,'Original strip',25,INK,True)
        if reveal:
            mask=(1<<width)-1
            squares(d,753,397,24,width,test['actual'],mask & ~test['actual'])
        else:
            text(d,752,397,'Hidden for this test',23,MUTED)
        text(d,49,568,'Green = foreground     Blue = background     Gray = unknown',24)
        text(d,49,638,f"This was one of {stats['total']['mixed_windows']:,} tested patches that crossed a visible edge.",26)
        return im

    def outcomes():
        im,d=page('Did the player get more frogs home?', '90 seconds each  /  Same starting course for each pair')
        text(d,238,177,'Released player',27)
        text(d,765,177,'New jump timing',27)
        for i,(name,case) in enumerate(scores['courses'].items()):
            y=237+i*87
            text(d,48,y+12,name.title(),28)
            if name=='june':
                text(d,48,y+46,'Known course',16,MUTED)
            for x,role in zip((238,765),ROLES):
                run=case[role]
                picture=raster(root/name/'cameras'/role/'pictures',run['last_jpeg'])
                strip=picture.crop((0,0,860,112)).resize((412,54),Image.Resampling.LANCZOS)
                im.paste(strip,(x,y))
                text(d,x+423,y+14,f"{len(run['occupied_bays'])}/5",25,INK,True)
        text(d,50,612,'The hidden-strip reader was evaluated separately from these players.',23,MUTED)
        return im

    january = scores['courses']['january']
    start = january['comparison']['inputs']['first_changed']
    cameras = {r:camera(root/'january/cameras'/r) for r in ROLES}
    assert start == 244 and cameras['release'][1][start] == cameras['trial'][1][start]
    def live(tick):
        im,d = page('When did the two players split?', 'January  /  First fresh course  /  Live jump timing test')
        for x,role,title in ((47,'release','Released player'),(670,'trial','New jump timing')):
            directory,frames,actions=cameras[role]
            # Center the close-up on the frog at the first split in the two real games.
            view=raster(directory,frames[tick]).crop((287,6,491,140))
            im.paste(view.resize((559,367),Image.Resampling.NEAREST),(x,219))
            text(d,x,167,title,27,INK,True)
            last=max(f for f in actions if f<=tick)
            text(d,x,613,f'{tick/20:.2f} s    {actions[last]}',27,YES)
        text(d,47,675,'Both had received the same 244 pictures when the release jumped and the revision waited.',22,MUTED)
        return im

    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
         '-r','20','-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(output)]
    output.parent.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        def write(im,n):
            data=im.tobytes()
            for _ in range(n):
                process.stdin.write(data)
        for tick in range(1130,1149):
            write(historical(older,observation,tick,False),2)
        write(historical(older,observation,1148,True),76)
        write(withheld(False),52)
        write(withheld(True),76)
        for tick in range(start-6,start+19):
            write(live(tick),40 if tick==start else 2)
        write(outcomes(),80)
        process.stdin.close()
        if process.wait():
            raise RuntimeError('FFmpeg could not render the camera comparison')
    if scorecard:
        outcomes().save(scorecard)


if __name__ == '__main__':
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--scorecard',type=Path)
    args=cli.parse_args()
    sys.path.insert(0,str(args.root.resolve()/'source'))
    main(args.root.resolve(),args.output.resolve(),args.scorecard)

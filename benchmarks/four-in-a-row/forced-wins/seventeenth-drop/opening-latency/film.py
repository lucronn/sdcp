"""Show raw game pictures and the opening reply times for all three live starts."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
GAME=HERE.parents[2]
FONTS=GAME.parents[1]/'site/fonts'
spec=spec_from_file_location('board_camera',GAME/'film.py')
camera=module_from_spec(spec)
spec.loader.exec_module(camera)
PAPER,INK,MUTED='#f8f6ef','#152521','#405a50'
OLD,NEW='#9b5c29','#087358'
WIDTH,HEIGHT,FPS=1280,720,15


def read(p):
    return json.loads(p.read_bytes())


def text(draw,xy,words,size,fill=INK,bold=False):
    face='dm-sans-bold.ttf' if bold else 'dm-sans.ttf'
    draw.text(xy,words,font=ImageFont.truetype(str(FONTS/face),size),fill=fill,anchor='lt')


def render(root,output):
    games=read(HERE/'live.json')
    cold=read(HERE/'cold.json')['transfer']['median']
    rows=games['attempts']
    canvas=[r for r in rows if r['course']=='transfer']
    dashed=next(r for r in rows if r['role']=='trial' and r['course']=='development')
    source=root/'games'
    judges=read(GAME/'judge-cameras.json')
    track=camera.Track(source/canvas[0]['name'],judges['transfer'])
    finish=camera.Track(source/dashed['name'],judges['development'])
    key=canvas[0]['opening']['jpeg']
    assert all(r['opening']['jpeg']==key for r in canvas)
    assert sha256((source/canvas[0]['name']/'pictures'/(key+'.jpg')).read_bytes()).hexdigest()==key
    by_role={role:[g for g in canvas if g['role']==role] for role in ('parent','trial')}
    medians=games['canvas_median']
    scale=max(g['opening']['elapsed_ms'] for g in canvas)*1.06
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
         '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        for index in range(17*FPS):
            t=index/FPS
            image=Image.new('RGB',(WIDTH,HEIGHT),PAPER)
            d=ImageDraw.Draw(image)
            if t<6:
                text(d,(52,36),'The first move is the same.',48,bold=True)
                text(d,(54,108),'Both players read the empty board and pick the center column.',29,MUTED)
                game_frame=min(28,max(4,round(4+(t-2.5)*16)))
                pic=track.at(game_frame)
                image.paste(pic,(64,230))
                x=576
                text(d,(x,229),'Opening decision',33,bold=True)
                text(d,(x,288),'Median on 12 fresh starts per version',24,MUTED)
                for i,(role,name,color) in enumerate([('parent','Previous',OLD),('trial','Revised',NEW)]):
                    y=371+92*i
                    text(d,(x,y),name,28,color,bold=True)
                    text(d,(x+267,y-8),f"{cold[role]['wall_ms']:.0f} ms",39,color,bold=True)
                text(d,(54,665),'Original game camera  ·  Callback timed from received picture to chosen move',24,MUTED)
            elif t<12:
                text(d,(52,36),'Three live starts on the same board',48,bold=True)
                text(d,(54,109),'Each bar measures the opening request until the organizer receives the click.',27,MUTED)
                for i,(role,name,color) in enumerate([('parent','Previous',OLD),('trial','Revised',NEW)]):
                    base_y=201+209*i
                    text(d,(54,base_y),name,32,color,bold=True)
                    text(d,(54,base_y+50),f"{medians[role]['relay_ms']:.0f} ms median",25,MUTED)
                    for j,g in enumerate(by_role[role]):
                        ms=g['opening']['elapsed_ms']
                        x=360
                        y=base_y+j*50
                        length=round(680*ms/scale)
                        d.rounded_rectangle((x,y,x+length,y+20),radius=8,fill=color)
                        text(d,(x+length+20,y-2),f'{ms:.0f} ms',24,color,bold=True)
                text(d,(54,665),'Independent native games  ·  30 game seconds per run',24,MUTED)
            else:
                total=sum(r['turns'] for r in rows if r['role']=='trial')
                text(d,(52,36),f'The trial answered {total} of 596 turns.',48,bold=True)
                text(d,(54,108),'Across three canvas games and one dashed-grid game.',28,MUTED)
                end=round(20*dashed['terminal_s']) if dashed['terminal_s'] is not None else 596
                frame=min(end,max(4,round(end-70+(t-12)*33)))
                pic=finish.at(frame)
                image.paste(pic,(69,225))
                text(d,(574,265),'Dashed-grid opponent',32,bold=True)
                if dashed['drop_17']:
                    text(d,(574,335),f"Move 17: column {dashed['drop_17']['column']}",31,NEW,bold=True)
                result={'player win':'Win','computer win':'Loss','tie':'Draw','unfinished':'Unfinished'}[dashed['outcome']]
                if frame>=end:
                    text(d,(574,414),f"{result} at {end/20:g} game seconds",30,bold=True)
                text(d,(54,665),'Original game camera pictures  ·  Unscored contest practice',24,MUTED)
            process.stdin.write(image.tobytes())
        process.stdin.close()
        if process.wait():raise RuntimeError('Encoding failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('output',type=Path)
    a=cli.parse_args()
    render(a.originals,a.output)

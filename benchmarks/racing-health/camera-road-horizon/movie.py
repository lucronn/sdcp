"""Render the measured camera horizon and the live Z3 and V races."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from film import Camera,FPS,PAPER,MUTED,text


def data(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def pair_folder(root, name):
    return root/name/(name+'-trial')


def film(familiar, previous_v, dest, repeat=None):
    stats=data('familiar')['roads']
    rows=data('horizon')
    final=data('qualification')
    reruns=(data('repeat-registration').get('familiar',[]) if (HERE/'repeat-registration.json').exists() else [])
    if any(n in reruns for n in ('z3','v')) and repeat is None:
        raise ValueError('Pass the registered repeat for the Z3 or V film.')
    zroot=repeat if 'z3' in reruns else familiar
    vroot=repeat if 'v' in reruns else familiar
    z=[Camera(zroot/'z3'/('z3-'+role)) for role in ('release','trial')]
    v=[Camera(previous_v),Camera(pair_folder(vroot,'v'))]
    prior=json.loads((HERE.parent/'three-racing-crashes/traffic/crossings/regression.json').read_bytes())['roads']['v']
    prev_book=json.loads((HERE.parent/'three-racing-crashes/traffic/crossings/builds.json').read_bytes())['trial']['notebook']
    assert json.loads((previous_v/'practice.json').read_bytes())['notebook_sha256']==prev_book
    heading={'z3':'The crash the new racer could see coming','v':'The turn where the last trial lost one point'}
    @lru_cache(maxsize=2)
    def opening(name):
        camera=z[0] if name=='z3' else Camera(vroot/'v/v-release')
        row=rows[name]; board=camera.at(row['frame'],340)
        draw=ImageDraw.Draw(board)
        scale=340/256
        x=round(175*scale);car_y=round(row['committed'][1]*scale);top=max(0,round(row['final_top_row']*scale))
        draw.line((x,top,x,car_y),fill='#255c69',width=3)
        for yy in (top,car_y): draw.line((x-6,yy,x+6,yy),fill='#255c69',width=3)
        return board
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
         '-i','-','-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',dest]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for frame in range(33*FPS):
            img=Image.new('RGB',(1280,720),PAPER);d=ImageDraw.Draw(img)
            if frame<5*FPS:
                text(d,43,29,'How much road can the racer actually see?',43,bold=True)
                text(d,44,99,'It plans 26 ticks ahead. The bracket shows how much of that distance is on camera.',25,MUTED)
                for x,name in [(100,'z3'),(713,'v')]:
                    row=rows[name]
                    text(d,x,167,'Road '+name.upper()+'   /   '+str(row['seconds'])+' s',24,bold=True)
                    img.paste(opening(name),(x,217))
                    text(d,x,594,f"{row['visible_ticks']} of 26 ticks visible",30,bold=True)
                text(d,45,681,'Measured at the car’s committed height, before changing its steering.',20,MUTED)
            elif frame<27*FPS:
                on_z=frame<18*FPS
                name='z3' if on_z else 'v'
                tick=rows[name]['frame']-2*FPS+frame-(5 if on_z else 18)*FPS
                cams=z if on_z else v
                labels=('Previous release','Camera-horizon racer') if on_z else ('Previous crossing trial','Camera-horizon racer')
                scores=(stats[name]['release'] if on_z else prior['trial'],stats[name]['trial'])
                text(d,43,29,heading[name],43,bold=True)
                text(d,44,100,'Side-by-side practice cameras on the same layout and native game clock.',25,MUTED)
                for x,label,cam,r in zip((92,707),labels,cams,scores,strict=True):
                    text(d,x,158,label,27,bold=True);img.paste(cam.at(tick,406),(x,209))
                    text(d,x,642,f"{r['best']} points    /    {r['crashes']} crashes",25)
                text(d,42,694,f'{name.upper()}    {tick/FPS:.2f} s of 120 s    /    Captions show the full race.',18,MUTED)
            else:
                text(d,44,30,'Thirty paired practice roads',46,bold=True)
                for x,title in [(520,'Previous release'),(908,'Revised racer')]: text(d,x,144,title,25,bold=True)
                for i,(label,values) in enumerate([
                        ('Best-life points', [final['all_roads'][r]['best'] for r in ('release','trial')]),
                        ('Crashes', [final['all_roads'][r]['crashes'] for r in ('release','trial')]),
                        ('Crash-free roads', [final['crash_free'][r] for r in ('release','trial')]),
                        ('Points on eight new roads', [final['unseen'][r]['best'] for r in ('release','trial')])]):
                    y=235+i*85;text(d,46,y,label,29)
                    for x,val in zip((526,912),values): text(d,x,y,f'{val:,}',34,bold=True)
                text(d,45,652,'Each notebook played all 30 roads. Scores are the best photographed life on each road.',22,MUTED)
            encoder.stdin.write(img.tobytes())
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError('Could not encode the race cameras')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('familiar','previous_v','dest'): p.add_argument(key,type=Path)
    p.add_argument('--repeat-root',type=Path)
    a=p.parse_args()
    film(a.familiar.resolve(),a.previous_v.resolve(),a.dest.resolve(),a.repeat_root)

"""Render a synchronized comparison from the original dated practice cameras."""
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw


def render(study, public, clocks):
    sys.path.insert(0, str(public/'benchmarks/maze-last-return'))
    from exit_clip import frames, text
    report=json.loads((study/'october-result.json').read_bytes())
    moment=report['decision']
    first=moment['frame']
    pickup=report['first_refill']
    joined=report['rejoined']
    empty=report['shared_depletion']
    last=max(3404,pickup['frame']+12 if pickup else 3420)
    count=(last-first)//4+1
    labels=('october-control','october')
    films=[frames(study/(label+'.mp4'),first,count,(576,360)) for label in labels]
    fonts=public/'site/fonts'
    def picture(i,ending=False):
        image=Image.new('RGB',(1280,720),'#132528')
        draw=ImageDraw.Draw(image)
        text(draw,fonts,42,32,'Two routes back to the same square' if joined else 'Two routes on floor 25',50,bold=True)
        frame=first+4*i
        seconds=frame/20
        clock=f'{int(seconds)//60}:{seconds%60:04.1f}'
        text(draw,fonts,42,105,f'October maze practice  /  game clock {clock}',25,'#bbcfcc')
        for side,(x,name,title) in enumerate(zip((42,662),labels,('Original · went down','Revised · went left'))):
            text(draw,fonts,x,183,title,30,bold=True)
            row=clocks[name][frame//4-1]
            assert row['frame']==frame
            hud=row.get('hud') or {}
            status=f"Charge {hud['battery']}    Food {hud['nutrients']}" if 'battery' in hud and 'nutrients' in hud else 'Room changing'
            text(draw,fonts,x,229,status,21,'#c6d8d1')
            image.paste(films[side][i],(x,275))
        if ending:
            before,after=report['before']['best_score'],report['after']['best_score']
            line=(f'Both players finished with a ten-minute best of {before:,}.'
                  if before==after else f'The ten-minute best went from {before:,} to {after:,}.')
        elif i==0:
            line='Seven moves of charge. Only the left turn kept a battery within reach.'
        elif pickup and frame>=pickup['frame']:
            line=f"The revised player collected a battery. Charge went from {pickup['before_charge']} to {pickup['charge']}."
        elif empty and frame>=empty['frame']:
            line='Both players ran out of charge on the same frame.'
        elif joined and frame>=joined['frame']:
            line=f"The two routes meet again after {joined['delay_s']:g} seconds."
        else:
            line='The battery is to the left of the original fork.'
        text(draw,fonts,42,664,line,26)
        return image.tobytes()
    movie=study/'two-routes.mp4'
    command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','10',
             '-i','-','-an','-c:v','libx264','-crf','17','-preset','veryfast','-threads','1','-pix_fmt','yuv420p',
             '-movflags','+faststart',str(movie)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        def send(data,n):
            for _ in range(n):encoder.stdin.write(data)
        send(picture(0),20)
        for i in range(count):send(picture(i),2)
        send(picture(count-1,True),40)
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError('Could not encode both recorded cameras')
    return 60+2*count


if __name__=='__main__':
    import argparse
    from tempfile import TemporaryDirectory
    from verify_october import libraries
    here=Path(__file__).resolve().parent
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study',type=Path,default=here)
    parser.add_argument('--public',type=Path,default=here.parents[1])
    args=parser.parse_args()
    study,public=args.study.resolve(),args.public.resolve()
    prior=libraries(public,study)
    from bundles import restore
    with TemporaryDirectory() as temp:
        root=Path(temp)
        restore(study/'october-camera.tar.xz',root/'october-control')
        restore(study/'october.tar.xz',root/'october',prior/'october-control.tar.xz')
        rows={s:list(map(json.loads,(root/s/'turns.jsonl').read_text().splitlines())) for s in ('october','october-control')}
        print(render(study,public,rows),'video frames')

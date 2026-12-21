"""Render the original corridor pictures at the same game clock, followed by the two score photographs."""
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageOps
from verify import HERE, read, unpack

style = run_path(str(HERE.parents[1] / 'film.py'))
text, clock = style['text'], style['clock']
INK, MUTED, RULE = '#121c24', '#b6c7d0', '#44545e'


def corridor(image):
    w, h = image.size
    tile = min(w / 30, h / 22)
    left, top = (w - 30*tile)/2, (h - 20*tile)/2
    # The same ten columns and six rows in both original pictures, including the battery above the bend.
    box = (left+5.5*tile, top+13.5*tile, left+15.5*tile, top+19.5*tile)
    return image.crop(tuple(round(x) for x in box)).resize((580,348), Image.Resampling.LANCZOS)


def render():
    results = read(HERE/'results.json')
    passage = results['corridor']
    board = results['boards']['december']
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        unpack(HERE/'corridor-pictures.tar.xz',root/'photographs')
        photos = {}
        for row in passage['pictures']:
            for role in ('selected','trial'):
                with Image.open(root/'photographs'/role/f"{row['frame']:05d}.jpg") as im:
                    photos[role,row['frame']] = corridor(im.convert('RGB'))
        best = {}
        for role, archive in [('selected',HERE.parent/'retention-2026-12-11.tar.xz'),('trial',HERE/'december.tar.xz')]:
            dest=root/role
            unpack(archive,dest)
            peak=max((a['peak'] for a in read(dest/'practice.json')['maze_attempts'] if a['peak']),
                     key=lambda p:p['score'])
            with Image.open(dest/peak['image']) as im:
                best[role]=ImageOps.contain(im.convert('RGB'),(580,348)),peak
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','10',
             '-i','-','-an','-c:v','libx264','-threads','2','-crf','17','-preset','veryfast',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(HERE/'the-second-arrow.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as writer:
            for i in range(240):
                canvas=Image.new('RGB',(1280,720),INK)
                draw=ImageDraw.Draw(canvas)
                scores=i>=175
                if i<45:
                    row=passage['pictures'][1]
                    title='Both players have seen this corridor before.'
                    sub='On the second visit, each has 46 charge and two clear squares to the right.'
                    foot='These are the original game pictures, enlarged around the yellow player.'
                elif i<105:
                    row=passage['pictures'][2]
                    title='The next arrow is already in memory.'
                    sub='The trial checks the next two moves against the route it took on its first visit.'
                    foot='The board still looks the same. The selected player waits. The trial sends Right.'
                elif i<175:
                    row=passage['pictures'][min(7,3+(i-105)//14)]
                    title='The trial reaches the bend 0.2 seconds earlier.'
                    sub='Both cameras show the same instant. Each original picture spans one game decision.'
                    foot='Each player spent two charge to get there. The difference was one decision.'
                else:
                    title='What happened over ten minutes?'
                    before,after=board['before']['best_score'],board['after']['best_score']
                    if before==after:
                        sooner=best['selected'][1]['seconds']-best['trial'][1]['seconds']
                        sub=f'Both players scored {after:,} points. The trial got there {sooner:g} seconds earlier.'
                    else:
                        sub=f'December 11 practice board. Best visible score went from {before:,} to {after:,}.'
                    foot='Both players answered all 2,999 decisions. These are their original best-score pictures.'
                text(draw,(40,33),title,42,bold=True)
                text(draw,(41,100),sub,23,MUTED)
                draw.line((40,146,1240,146),fill=RULE,width=2)
                for x,role,label,color in [(40,'selected','Selected player','#edc17e'),(660,'trial','Trial','#82dfc6')]:
                    text(draw,(x,166),label,26,color,True)
                    if scores:
                        im, peak=best[role]
                        caption=f"{peak['score']:,} points"
                        detail=f"Floor {peak['floor']}   ·   {peak['nutrients']} nutrients"
                        when=peak['seconds']
                    else:
                        im=photos[role,row['frame']]
                        obs=row[role]
                        caption={'skip':'Wait','ArrowRight':'Right','ArrowUp':'Up','ArrowDown':'Down','ArrowLeft':'Left'}[obs['key']]
                        detail=f"{obs['charge']} charge"
                        when=row['seconds']
                    text(draw,(x+465,172),clock(when),20,MUTED)
                    canvas.paste(im,(x+(580-im.width)//2,214))
                    draw.rectangle((x,214,x+580,562),outline=RULE,width=2)
                    text(draw,(x,581),caption,30,color,True)
                    text(draw,(x+255,588),detail,21)
                draw.line((40,635,1240,635),fill=RULE,width=2)
                text(draw,(41,658),foot,23)
                if i==120:
                    canvas.save(HERE/'the-second-arrow.jpg',quality=92)
                writer.stdin.write(canvas.tobytes())
            writer.stdin.close()
            if writer.wait():
                raise RuntimeError('The comparison could not be encoded')


if __name__=='__main__':
    render()

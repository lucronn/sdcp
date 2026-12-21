"""Render the side-by-side crossing from both full camera recordings and the original peak pictures."""
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image,ImageDraw,ImageOps
from measure import CASES,HERE,read,unpack
style=run_path(str(HERE.parent/'film.py'))
text,clock=style['text'],style['clock']


def ramp(first,last,phase):
    return 4*round((first+(last-first)*min(1,max(0,phase)))/4)


def footage(frame,proof,study):
    h,o,n=(proof[k] for k in ('historical_exit','installed_retry_exit','trial_retry_exit'))
    fork=proof['first_different_reply']
    if frame<45:
        return ('The first route left more charge upstairs.',
                'Same player, same maze. These are its first two arrivals on floor six.',
                [('First visit','old',h['frame']),('Installed retry','old',o['frame'])],
                'The first route collected two flowers and two batteries.')
    if frame<80:
        return ('Five floors in, the trial remembers a turn.',
                'Both players have the same picture. The trial can follow a crossing it completed earlier.',
                [('Installed  ·  '+fork['installed'][5:],'old',fork['frame']),
                 ('Trial  ·  '+fork['trial'][5:],'new',fork['frame'])],
                f"The two runs agreed for {fork['frame']//4-1} pictures and replies before this choice.")
    if frame<170:
        return ('Two routes through the same room.',
                'Each camera advances to its own arrival on floor six. The clocks show elapsed game time.',
                [('Installed retry','old',ramp(fork['frame'],o['frame'],(frame-80)/74)),
                 ('Trial retry','new',ramp(fork['frame'],n['frame'],(frame-80)/74))],
                f"The earlier crossing predicted {proof['prior_route_price']['predicted_exit_charge']} charge at the stairs.")
    if frame<218:
        old=proof['arrivals']['selected']['2'].get('7',o)
        new=proof['arrivals']['crossing_trial']['2'].get('7',n)
        return ('What made it upstairs',
                'The two pictures show what each player had left on the second attempt.',
                [('Installed retry','old',old['frame']),('Trial retry','new',new['frame'])],
                'On floor seven, the nearest battery was nine steps from the entrance.')
    if frame<266:
        exit_frame=proof['arrivals']['crossing_trial']['2']['8']['frame']
        depleted=round(20*study['games']['selected']['attempts'][1]['depleted_s'])
        return ('Two units left at the top of the stairs.',
                'The installed player ran dry on seven. At the entrance to eight, the trial found a flower.',
                [('Installed  ·  Depleted','old',depleted),
                 ('Trial  ·  Next floor','new',ramp(exit_frame,exit_frame+12,(frame-231)/16))],
                'The catch on floor eight took its charge from two to twelve.')
    return None


def extract(movie,frames,folder):
    folder.mkdir()
    selected=sorted(set(frames))
    expression='select='+ '+'.join(f'eq(n\\,{f//4-1})' for f in selected)
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-vf',expression,'-fps_mode','vfr','-q:v','2',
                    str(folder/'%04d.jpg')],check=True)
    paths=sorted(folder.glob('*.jpg'))
    assert len(paths)==len(selected)
    return dict(zip(selected,paths))


def pane(canvas,draw,box,label,row,image,accent):
    x,y=box
    text(draw,(x,y),label,23,accent,True)
    text(draw,(x+465,y+3),clock(row['seconds']),21,'#c4cbd0')
    with Image.open(image) as src:
        picture=ImageOps.contain(src.convert('RGB'),(578,345),Image.Resampling.LANCZOS)
    canvas.paste(picture,(x+(578-picture.width)//2,y+38))
    text(draw,(x,y+400),f"Floor {row['hud']['floor']}",24)
    text(draw,(x+160,y+397),f"{row['hud']['battery']} charge",27,accent,True)
    text(draw,(x+370,y+400),f"Score {row['hud']['score']}",22)


def encode(proof=None,study=None):
    import json
    proof=read(HERE/'crossing.json') if proof is None else proof
    study=read(HERE/'results.json') if study is None else study
    timeline=[footage(i,proof,study) for i in range(320)]
    with TemporaryDirectory() as folder:
        tmp=Path(folder)
        cameras={}
        for side,case,movie in [('old','selected',HERE.parent/'selected-opening.mp4'),
                               ('new','crossing_trial',HERE/'full-trial.mp4')]:
            dest=tmp/case
            unpack(CASES[case][0],dest)
            rows={r['frame']:r for r in map(json.loads,(dest/'turns.jsonl').read_text().splitlines())}
            frames=[frame for scene in timeline if scene for _,s,frame in scene[2] if s==side]
            pictures=extract(movie,frames,tmp/side)
            receipt=read(dest/'practice.json')
            peak=max((a['peak'] for a in receipt['maze_attempts'] if a['peak']),key=lambda r:r['score'])
            cameras[side]=rows,pictures,dest/peak['image'],rows[peak['frame']]
        command=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','10',
                 '-i','-','-an','-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p',
                 '-movflags','+faststart',str(HERE/'what-went-upstairs.mp4')]
        with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
            for i,scene in enumerate(timeline):
                canvas=Image.new('RGB',(1280,720),'#101b23')
                draw=ImageDraw.Draw(canvas)
                if scene:
                    title,subtitle,panels,foot=scene
                else:
                    old,new=(study['games'][k] for k in ('selected','crossing_trial'))
                    title=f"Ten-minute best score   {old['best_score']} → {new['best_score']}"
                    subtitle=f"Highest floor   {old['highest_confirmed_floor']} → {new['highest_confirmed_floor']}     ·     Floor-seven depletions   {old['floor_seven_depletions']} → {new['floor_seven_depletions']}"
                    panels=[('Installed best','old',None),('Trial best','new',None)]
                    foot='Original score pictures from the same dated maze. Both players answered all 2,999 turns.'
                text(draw,(40,35),title,42,bold=True)
                text(draw,(42,100),subtitle,23,'#b9cad2')
                draw.line((40,142,1240,142),fill='#3c4e59',width=2)
                for x,(label,side,frame),accent in zip((40,660),panels,('#f2c279','#81debd')):
                    rows,pictures,peak,peak_row=cameras[side]
                    pane(canvas,draw,(x,158),label,rows[frame] if frame else peak_row,pictures[frame] if frame else peak,accent)
                draw.line((40,622,1240,622),fill='#3c4e59',width=2)
                text(draw,(42,651),foot,23)
                if i==252:
                    canvas.save(HERE/'what-went-upstairs.jpg',quality=91)
                encoder.stdin.write(canvas.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('Comparison film failed to encode')


if __name__=='__main__':
    encode()

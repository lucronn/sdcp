"""Show the registered three-course comparison using only the original game cameras."""
import argparse
from bisect import bisect_right
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from film import camera, text, PAPER, INK, BASE, TRIAL
from measure import bay_bounds


def show(root, results, output):
    forecasts=json.loads((HERE/'forecasts.json').read_bytes())
    output.parent.mkdir(parents=True,exist_ok=True)
    command=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
             '-s','1280x720','-r','20','-i','-','-an','-c:v','libx264','-crf','19',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        def write(image,n=1):
            data=image.tobytes()
            for _ in range(n):
                proc.stdin.write(data)
        for name,case in results['courses'].items():
            sources={role:camera(root/name/'cameras'/role) for role in ('release','trial')}
            forecast=forecasts.get(name)
            if forecast:
                bay,=forecast['predicted_bays']
                assert forecast['next_confirmed_bays']==[bay]
                directory,photos,_=sources['trial']
                bounds=bay_bounds((directory/(photos[min(photos)]+'.jpg')).read_bytes())
                observed=forecast['next_frame']
                delay=forecast['predicted_seconds_from_decision']
            frames={role:sorted(cam[1]) for role,cam in sources.items()}
            moves={role:sorted(cam[2]) for role,cam in sources.items()}
            diff=case['comparison']['first_difference']
            changes=case['trial']['changes']
            anchor=diff['frame'] if diff else (changes[0]['frame'] if changes else 40)
            @lru_cache(maxsize=12)
            def photo(role,tick):
                directory,photos,_=sources[role]
                raw=(directory/(photos[tick]+'.jpg')).read_bytes()
                assert sha256(raw).hexdigest()==photos[tick]
                with Image.open(BytesIO(raw)) as im:
                    return im.convert('RGB').resize((560,463),Image.Resampling.LANCZOS)
            def scene(tick,final=False):
                page=Image.new('RGB',(1280,720),PAPER)
                draw=ImageDraw.Draw(page)
                text(draw,48,25,'Does a shorter wait help on a new river?',41,bold=True)
                text(draw,49,87,name.title()+' course   /   two independent ten-minute games',23)
                for x,role,label,color in ((48,'release','Released player',BASE),(674,'trial','Experimental player',TRIAL)):
                    requested=case[role]['last_frame'] if final else tick
                    index=bisect_right(frames[role],requested)-1
                    if index<0: continue
                    native=frames[role][index]
                    page.paste(photo(role,native),(x,157))
                    if forecast and role=='trial' and not final and tick>=anchor:
                        left,right=bounds[bay-1]
                        draw.rectangle((x+round(left*560/920)-3,157+8,
                                        x+round(right*560/920)+3,157+33),outline=TRIAL,width=3)
                    text(draw,x,123,label,24,color,True)
                    if final:
                        n=len(case[role]['occupied_bays'])
                        line=f"{n}/5 frogs home   ·   {case[role]['ending']}"
                    else:
                        step=bisect_right(moves[role],native)-1
                        key=sources[role][2][moves[role][step]] if step>=0 else 'opening'
                        line=f'{native/20:.2f} s   ·   {key}'
                    text(draw,x,633,line,25,color,True)
                if final:
                    caption='Last delivered pictures of both games.'
                    if not case['comparison']['all_pictures_through_decision']:
                        caption+=' The January release missed the 0.40 s observation.'
                elif forecast and tick>=observed:
                    caption=f'The camera confirms bay {bay} after {forecast["observed_seconds_from_decision"]:.2f} s.'
                elif forecast and tick>=anchor:
                    caption=f'Starting with a wait, the trial projects bay {bay} in {delay:.2f} s.'
                elif diff and not case['comparison']['all_pictures_through_decision']:
                    missing=case['comparison']['missing_decision_frames']
                    role=next(r for r in ('release','trial') if missing[r])
                    caption=f"{role.title()} missed an observation at {missing[role][0]/20:.2f} s. First different input at {diff['seconds']:.2f} s."
                elif diff:
                    caption='First different input on this course'
                elif case['comparison']['all_pictures_through_decision'] and case['comparison']['all_prior_controls']:
                    caption='Both players gave the same inputs through the game'
                else:
                    caption='The two recordings agree at their shared input times'
                text(draw,49,680,caption,19)
                return page
            for tick in range(max(1,anchor-24),anchor):
                write(scene(tick))
            write(scene(anchor),34)
            through=observed+7 if forecast else anchor+25
            for tick in range(anchor+1,min(through+1,max(frames['trial'])+1)):
                write(scene(tick))
                if forecast and tick==observed:
                    write(scene(tick),31)
            write(scene(0,True),52)
        page=Image.new('RGB',(1280,720),PAPER)
        draw=ImageDraw.Draw(page)
        text(draw,52,42,'How many frogs reached home?',48,bold=True)
        text(draw,54,123,'Three previously unplayed courses. Five home bays on each.',26)
        text(draw,573,225,'Released',31,BASE,True)
        text(draw,897,225,'Experimental',31,TRIAL,True)
        for i,(name,case) in enumerate(results['courses'].items()):
            y=307+i*78
            text(draw,55,y,name.title(),37,bold=True)
            text(draw,575,y,str(len(case['release']['occupied_bays'])),38,BASE,True)
            text(draw,899,y,str(len(case['trial']['occupied_bays'])),38,TRIAL,True)
        gaps=[name.title() for name,case in results['courses'].items() if not case['comparison']['all_pictures_through_decision']]
        text(draw,53,608,('Incomplete comparison before the first different move on '+', '.join(gaps)+'.'
                          if gaps else 'Scores read from the original game pictures.'),24)
        write(page,70)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('FFmpeg could not encode the camera comparison')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','results','output'):
        p.add_argument(arg,type=Path)
    args=p.parse_args()
    show(args.root,json.loads(args.results.read_bytes()),args.output)

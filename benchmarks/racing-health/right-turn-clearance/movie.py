"""Render the two matched approaches and all six scores from original participant cameras."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, PAPER, MUTED, text

LABELS = {'early': 'Turn 0.20 s earlier', 'double': 'Hold right 0.10 s', 'triple': 'Hold right 0.15 s'}


def render(root, original, out):
    data = json.loads((HERE/'results.json').read_bytes())
    assert data['control_reproduced']
    cases = data['cases']
    def record(name):
        group = 'repeat' if 'repeat-' + name in cases else 'first'
        return root/group/name/'holdout4-player', cases[group+'-'+name]
    reference = Camera(record('control')[0])
    assert reference.frames == Camera(original).frames
    comparisons = []
    for life, crash in enumerate(data['original']['crash_frames'], start=1):
        trials = []
        for label in LABELS:
            folder, row = record(f'life{life}-{label}')
            if row['eligible']:
                trials.append((row['points'], row['end'], label, folder))
        _, _, label, folder = max(trials)
        comparisons.append((life, crash, label, Camera(folder)))
    command = ['ffmpeg','-y','-v','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720',
               '-framerate',str(FPS),'-i','-','-an','-c:v','libx264','-crf','19','-preset','fast',
               '-pix_fmt','yuv420p','-movflags','+faststart',out]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(29*FPS):
            image = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(image)
            if frame < 5*FPS:
                text(d,45,26,'How early does the racer need to turn?',46,bold=True)
                text(d,47,102,'Road 680443. The same orange obstacle ended two lives.',27,MUTED)
                board = reference.at(892,512)
                image.paste(board.crop((158,350,354,506)).resize((440,350),Image.Resampling.NEAREST),(62,223))
                text(d,557,215,'44.60 seconds',33,bold=True)
                text(d,557,275,'The blue car is on the green stripe.',27)
                text(d,557,322,'The orange block is coming down.',27)
                text(d,557,431,'I changed one steering reply.',30,bold=True)
                text(d,557,487,'Every later choice was the racer’s.',27)
                text(d,47,649,'Original participant camera, enlarged. One tick is 50 milliseconds.',24,MUTED)
            elif frame < 21*FPS:
                segment = (frame-5*FPS)//(8*FPS)
                step = (frame-5*FPS)%(8*FPS)
                life, crash, label, other = comparisons[segment]
                tick = (884 if life==1 else 1800) - 18 + step//2
                text(d,46,26,f'Life {life}   /   {tick/FPS:.2f} seconds',45,bold=True)
                text(d,46,100,'Two fresh practice races, synchronized at half speed.',27,MUTED)
                for x, camera, heading in ((78,reference,'Original steering'),(667,other,LABELS[label])):
                    text(d,x,166,heading,29,bold=True)
                    image.paste(camera.at(tick,424),(x,219))
                text(d,48,663,'The clock and both cameras advance together.',22,MUTED)
            else:
                text(d,46,30,'Where did each life end?',47,bold=True)
                text(d,48,105,'Points on the affected life and the race clock when it ended.',27,MUTED)
                xs = (57,504,885)
                for x,heading in zip(xs,('Right steering','First life','Second life')):
                    text(d,x,189,heading,30,bold=True)
                rows = [('Original 0.05 s', *zip(data['original']['cards'],data['original']['crash_frames']))]
                for label,title in LABELS.items():
                    entries = []
                    for life in (1,2):
                        _,r=record(f'life{life}-{label}')
                        entries.append((r['points'],r['end']) if r['eligible'] else (None,None))
                    rows.append((title,*entries))
                for i,(heading,*scores) in enumerate(rows):
                    y=274+i*75
                    text(d,xs[0],y,heading,29)
                    for x,(points,end) in zip(xs[1:],scores):
                        value = 'Unresolved' if end is None else f'{points} pts  /  {end/FPS:.2f} s'
                        text(d,x,y,value,28,bold=True)
                text(d,50,626,'The full race ends at 120 s. Each change was tested from the original start.',24,MUTED)
            encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('root','original','out'):
        cli.add_argument(key,type=Path)
    args = cli.parse_args()
    render(args.root,args.original,args.out)

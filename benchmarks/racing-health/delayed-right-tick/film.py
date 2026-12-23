"""Show the original and exchanged 50 ms right press using the native cameras."""
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def render(root, output):
    name = 'timing3'
    reports = json.loads((HERE / 'results.json').read_bytes())
    assert reports['conclusions'][name]['eligible']
    repeats_file = HERE / 'repeats.json'
    repeats = json.loads(repeats_file.read_bytes()) if repeats_file.is_file() else []
    measured = {}
    for mode in ('control','exchange'):
        case = name + '-' + mode
        batch = 'repeat' if case in repeats else 'first'
        for role in ('release','trial'):
            r = reports['attempts'][batch+'/'+case][role]
            measured[mode,role] = (Camera(root/batch/case/(case+'-'+role)), r['race'])
    target = json.loads((HERE / 'choices.json').read_bytes())[name]
    later = json.loads((HERE / 'later-turn.json').read_bytes())['trial']
    start = later['frame'] - 25
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
               '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i in range(20*FPS):
            draw_on = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(draw_on)
            if i < 14*FPS:
                opening = i < 7*FPS
                tick = max(1,target['frame']-20) + i//2 if opening else start + (i-7*FPS)//2
                title = 'One right press, 50 milliseconds apart' if opening else f"Same opening press. Different turn at {later['frame']/FPS:.2f} s."
                text(d,42,25,title,45,bold=True)
                text(d,44,101,f'Road 629503   /   Game clock {tick/FPS:.2f} s   /   Half speed',26,MUTED)
                runs = [(measured['control','release'],'Released driver'),
                        (measured['control' if opening else 'exchange','trial'],'Wider driver')]
                for j,((cam,row),label) in enumerate(runs):
                    x = 100+610*j
                    text(d,x,165,label,29,bold=True)
                    draw_on.paste(cam.at(tick,396),(x,214))
                    if opening:
                        desc = 'Right press at 3.00 s' if j==0 else 'Right press at 3.05 s'
                    else:
                        role = 'release' if j == 0 else 'trial'
                        desc = ' · '.join('+'.join(k.removeprefix('Arrow') for k in keys) or 'Wait'
                                          for keys in later['applied'][role])
                    text(d,x,640,desc,24,GREEN if j and not opening else INK,True)
            else:
                text(d,42,35,'Which first turn did each driver get?',47,bold=True)
                text(d,44,111,'Only that one reply was exchanged. All subsequent decisions were its own.',25,MUTED)
                for x,label in ((50,'Driver'),(470,'Right first'),(850,'Wait, then right')):
                    text(d,x,224,label,29,MUTED,True)
                for j,(role,label,modes) in enumerate([('release','Released',('control','exchange')),('trial','Wider turn',('exchange','control'))]):
                    y = 320 + 142*j
                    text(d,50,y,label,35,bold=True)
                    for x,mode in zip((470,850),modes,strict=True):
                        row=measured[mode,role][1]
                        text(d,x,y,f"{row['best']} points",33,bold=True)
                        c=len(row['crash_frames'])
                        text(d,x,y+54,f"{c} crash" + ('' if c==1 else 'es'),26,MUTED)
            encoder.stdin.write(draw_on.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    render(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

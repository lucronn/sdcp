"""Render the diverging controls and the extra crash on the fifth unopened road."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, PAPER, MUTED, text


def render(root, output):
    road = 'fresh5'
    repeats = json.loads((HERE / 'repeats.json').read_text())
    assert road not in repeats['unseen']
    report = json.loads((HERE / 'first-unseen.json').read_text())
    rows = report['roads'][road]
    difference = report['comparisons'][road]
    first = difference['first_different_request']
    impact = rows['trial']['crash_frames'][-1]
    assert rows['trial']['crashes'] == rows['release']['crashes'] + 1
    assert rows['release']['crash_frames'] == rows['trial']['crash_frames'][:-1]
    cameras = []
    for role, title in [('release', 'Previous racer'), ('trial', 'Last reading added')]:
        folder = root / 'unseen' / road / (road + '-' + role)
        camera = Camera(folder)
        turns = map(json.loads, (folder / 'turns.jsonl').read_text().splitlines())
        turn = next(row for row in turns if row['frame'] == first)
        assert camera.frames[first] == turn['image_sha256'] == difference['picture_at_request'][0]
        if role == 'release':
            assert turn['tool'] == 'skip'
        else:
            steps = turn['params']['steps']
            assert turn['tool'] == 'sequence' and [(s['keys'],s['duration_frames']) for s in steps if s['duration_frames']] == [([],1),(['ArrowUp'],3)]
        cameras.append((role,title,camera))
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(FPS),
           '-i','-','-an','-c:v','libx264','-crf','19','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',output]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for frame in range(18 * FPS):
            early = frame < 8 * FPS
            tick = first - 28 + frame // 2 if early else impact - 66 + (frame - 8 * FPS) // 2
            img = Image.new('RGB', (1280,720), PAPER)
            draw = ImageDraw.Draw(img)
            text(draw,46,25,'A different road, a different outcome',42,bold=True)
            line = (f'First {difference["matched_prior_requests"]} decisions matched. Then debris hid the car at {first/FPS:.2f} s.'
                    if early else f'Both crashed once. At {impact/FPS:.2f} s the revised racer crashed again.')
            text(draw,47,91,line,25,MUTED)
            for i,(role,title,camera) in enumerate(cameras):
                x = 76 + i*603
                text(draw,x,150,title,28,bold=True)
                img.paste(camera.at(tick,420),(x,203))
                if early:
                    label = 'Sent no new keys' if role == 'release' else 'Waited 50 ms, then pressed up for 150 ms'
                else:
                    row = rows[role]
                    label = f'{row["best"]} best life  /  {row["crashes"]} crash' + ('' if row['crashes'] == 1 else 'es')
                text(draw,x,635,label,21,bold=True)
            text(draw,76,681,f'Road 518136     ·     race clock {tick/FPS:.2f} s     ·     half speed',20,MUTED)
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    render(args.root, args.output)

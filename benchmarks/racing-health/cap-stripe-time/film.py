"""Render synchronized organizer cameras with the competing steering options at the actual turn."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'after-result-card'))
from replay import ACCENT, BG, Camera, FPS, MUTED, TEXT, font


def label(draw, x, y, value, size, color=TEXT, bold=False):
    draw.text((x,y), value, fill=color, font=font(size,bold))


def viewport(row, cameras, tick, subtitle, *, choices=None, finish=False):
    frame = Image.new('RGB', (960,640), BG)
    draw = ImageDraw.Draw(frame)
    label(draw,25,12,f"Off Line   /   Road {row['seed']}",31,bold=True)
    label(draw,810,20,f"{tick/20:.1f} s",22,MUTED)
    label(draw,25,64,subtitle,20,MUTED)
    for x, role, title, camera in zip((28,510),('release','trial'),
                                       ('Current driver','Half-interval limit'),cameras,strict=True):
        label(draw,x,111,title,25,bold=True)
        frame.paste(camera.image(tick),(x,161))
        state = row[role]
        crashes = bisect_right(state['crash_frames'],tick)
        if choices:
            choice = choices[role]
            plan = 'Wider turn' if choice['took_wide'] else 'Ordinary turn'
            count = choice['stripe_ticks'][int(choice['took_wide'])]
            label(draw,x,563,plan,22,ACCENT,True)
            label(draw,x,599,f"Predicted time on stripe   {count} / 4 ticks",18)
        elif finish:
            label(draw,x,563,f"Best life   {state['best_life']} points",23,ACCENT,True)
            label(draw,x,599,f"{crashes} crash" + ('' if crashes == 1 else 'es'),19)
        else:
            label(draw,x,565,f"{crashes} crash" + ('' if crashes == 1 else 'es'),22,ACCENT,True)
    return frame


def frames(root, report, original):
    for name in ('height1','confirm11','open6'):
        row = report['controls']['roads'][name]
        folder = root / ('repeat' if 'original_clock' in row else 'roads')
        cameras = [Camera(folder,name,role,row[role]) for role in ('release','trial')]
        seed = str(row['seed'])
        choices = {role:original[role][seed] for role in ('release','trial')}
        target = choices['release']['frame']
        for role, camera in zip(choices,cameras,strict=True):
            choice = choices[role]
            turns = [json.loads(line) for line in (camera.race/'turns.jsonl').read_bytes().splitlines()]
            turn = next(t for t in turns if t['frame'] == target)
            assert turn['image_sha256'] == choice['picture']
            assert [turn['tool'],turn['params']] == choice['actual']
        introduction = 'Both cars have already crashed once. The green stripe earns points.'
        for tick in range(target-40,target,2):
            yield viewport(row,cameras,tick,introduction)
        old_ticks, wider_ticks = choices['release']['stripe_ticks']
        caption = f"The car expects {old_ticks} of 4 ticks on the stripe if it holds its line, {wider_ticks} if it goes wider."
        pause = viewport(row,cameras,target,caption,choices=choices)
        for _ in range(29):
            yield pause
        split = row['first_different_control']
        end = min(target+69,split) if split is not None and split > target else target+69
        for tick in range(target+2,end,2):
            yield viewport(row,cameras,tick,'The cars now execute the recorded steering requests.')
        if split is not None and split != target:
            decision = row['steering']['over_budget'][0]
            assert split == decision['frame']
            for camera in cameras:
                assert camera.hashes[split] == decision['picture']
            cost = decision['stripe_ticks'][0] - decision['stripe_ticks'][1]
            fill = round(100 * decision['pictured_car']['health_fill'])
            caption = f"Next disagreement. The wider turn costs {cost} stripe ticks. The car shows {fill}% health."
            actual = {'release':{**decision,'took_wide':True},'trial':decision}
            split_frame = viewport(row,cameras,split,caption,choices=actual)
            for _ in range(29):
                yield split_frame
        finish = viewport(row,cameras,2396,'Finish after two game minutes.',finish=True)
        for _ in range(23):
            yield finish
    fresh = report['fresh']
    frame = Image.new('RGB',(960,640),BG)
    draw = ImageDraw.Draw(frame)
    label(draw,28,32,'16 new roads',36,bold=True)
    label(draw,28,96,'Two minutes each. Total points add up the best life on each road.',23,MUTED)
    for x, role, title in ((30,'release','Current driver'),(510,'trial','Half-interval limit')):
        label(draw,x,211,title,25,bold=True)
        total = fresh['totals'][role]
        label(draw,x,280,f"{total['best_life']:,} points",40,ACCENT,True)
        label(draw,x,359,f"{total['crashes']} crashes",28)
    rejected = len(fresh['declined_eligible_turn'])
    label(draw,30,497,f"The cost limit changed a steering choice on {rejected} of the 16 new roads.",23,MUTED)
    for _ in range(42):
        yield frame


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    report = json.loads((HERE/'results.json').read_bytes())
    choices = json.loads((HERE/'prior-choices.json').read_bytes())
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x640',
               '-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19',
               '-pix_fmt','yuv420p','-movflags','+faststart',str(args.output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for frame in frames(args.root,report,choices):
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit('Video encoding failed')

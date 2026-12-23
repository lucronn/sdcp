"""Show a fresh road from the paired cameras, then show all sixteen results."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import ACCENT, BG, Camera, FPS, MUTED, TEXT, font


def text(draw, point, value, size, color=TEXT, *, bold=False, anchor=None):
    draw.text(point, value, fill=color, font=font(size, bold), anchor=anchor)


def page(title, sub):
    image = Image.new('RGB', (960, 590), BG)
    draw = ImageDraw.Draw(image)
    text(draw, (28, 15), title, 31, bold=True)
    text(draw, (29, 60), sub, 19, MUTED)
    return image, draw


def scoreboard(group):
    old, new = (group['totals'][r] for r in ('release','trial'))
    image, draw = page('16 new roads · Two minutes each',
                       'Each row gives one road’s best scores. Previous notebook on the left, retry driver on the right.')
    for i, row in enumerate(group['roads'].values()):
        x = 30 + 464 * (i // 8)
        y = 117 + 45 * (i % 8)
        previous, trial = (row[role] for role in ('release', 'trial'))
        difference = trial['best_life'] - previous['best_life']
        color = TEXT
        if difference > 0:
            color = ACCENT
        elif difference < 0:
            color = '#f4b89b'
        text(draw, (x, y), str(row['seed']), 18, MUTED)
        text(draw, (x+105, y), f"{previous['best_life']}   /   {trial['best_life']}", 21, color, bold=True)
        text(draw, (x+281, y+2), f"{previous['crashes']} / {trial['crashes']} crashes", 16, MUTED)
    draw.line((28, 492, 932, 492), fill=MUTED)
    text(draw, (28, 513), f"Total points   {old['best_life']:,}  /  {new['best_life']:,}", 26, bold=True)
    text(draw, (520, 513), f"Crashes   {old['crashes']}  /  {new['crashes']}", 26, bold=True)
    return image


def point_in_race(row, cameras, tick, title, sub, speed, final=False, *,
                  names=('Previous notebook','Wider steering after a crash')):
    image, draw = page(title, sub)
    text(draw,(932,31),f'{tick/20:.1f} s  ·  {speed}',18,MUTED,anchor='ra')
    for x, role, name, camera in zip((29,510),('release','trial'),names,cameras,strict=True):
        text(draw,(x,106),name,23,bold=True)
        image.paste(camera.image(tick),(x,147))
        count=bisect_right(row[role]['crash_frames'],tick)
        caption=f"{count} crash" + ('' if count==1 else 'es')
        if final:
            caption += f"    ·    Best score {row[role]['best_life']}"
        text(draw,(x,545),caption,21,ACCENT)
    return image


def examples(group):
    rows=group['roads']
    changed=group['changed_steering']
    def delta(name):
        return rows[name]['trial']['best_life'] - rows[name]['release']['best_life']
    if changed:
        low, high = min(changed, key=delta), max(changed, key=delta)
        return list(dict.fromkeys((max((high,low), key=lambda n:abs(delta(n))), high, low)))
    crashed=next((n for n,r in rows.items() if r['release']['crashes']),None)
    clean=next(iter(group['clean_release_roads']),None)
    return [n for n in (crashed,clean) if n is not None] or [next(iter(rows))]


def render(root, repeat, group):
    sheet=scoreboard(group)
    for _ in range(30):
        yield sheet
    for name in examples(group):
        row=group['roads'][name]
        location=repeat if 'original_clock' in row else root
        cameras=[Camera(location,name,r,row[r]) for r in ('release','trial')]
        moment=row['first_different_control']
        card=row['release']['first_result_decision']
        title=f"Unseen road {row['seed']}"
        if card:
            t=card['frame']
            caption='Both cars reach the first scorecard with the same pictures and controls.'
            for tick in range(max(1,t-45),t+1,2):
                yield point_in_race(row,cameras,tick,title,caption,'1×')
            pause=point_in_race(row,cameras,t,title,caption,'Paused')
            for _ in range(12): yield pause
        if moment is not None:
            for tick in range(max(1,moment-22),min(2397,moment+101),2):
                yield point_in_race(row,cameras,tick,title,'The first different steering request comes at '
                                    + f'{moment/20:.1f} game seconds.','1×')
        else:
            for tick in range(420,1321,30):
                yield point_in_race(row,cameras,tick,title,'Both drivers chose the same controls all the way to the finish.','15×')
        final=point_in_race(row,cameras,2396,title,'Each number below is the best score earned in one life.','Finish',True)
        for _ in range(30): yield final
    for _ in range(48):
        yield sheet


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roads',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--repeats',type=Path)
    args=parser.parse_args()
    group=json.loads((HERE/'results.json').read_bytes())['fresh']
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x590',
         '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(args.output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as child:
        for shot in render(args.roads,args.repeats,group): child.stdin.write(shot.tobytes())
        child.stdin.close()
        if child.wait(): raise SystemExit('Video encoding failed')

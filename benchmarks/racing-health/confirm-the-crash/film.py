"""Show the same two game clocks at each scorecard, using the original organizer cameras."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'after-result-card/fresh-roads'))
from movie import ACCENT, Camera, FPS, MUTED, page, point_in_race, text


def scenes(root, report):
    familiar = report['controls']['roads']
    fresh = report['fresh']
    examples = [(name, familiar[name], 'Familiar') for name in ('height1','open6')]
    if fresh['changed_steering']:
        name = max(fresh['changed_steering'], key=lambda n: abs(
            fresh['roads'][n]['trial']['best_life'] - fresh['roads'][n]['release']['best_life']))
        examples.append((name, fresh['roads'][name], 'New'))
    for name, row, group in examples:
        path = root / ('repeat' if 'original_clock' in row else 'roads')
        cameras = [Camera(path, name, role, row[role]) for role in ('release','trial')]
        title = f"{group} road {row['seed']}"
        def shot(tick, caption, speed, final=False):
            return point_in_race(row, cameras, tick, title, caption, speed, final,
                                 names=('Switch after one crash','Wait for two matching scores'))
        first = row['release']['first_result_decision']['frame']
        for tick in range(max(1, first-60), first, 2):
            yield shot(tick, 'Both drivers have seen exactly the same road so far.', '1×')
        for _ in range(18):
            yield shot(first, 'First crash. The left driver can change its line. The right driver waits.', 'Paused')
        last_crashes = sorted(set(row['release']['crash_frames'][1:] + row['trial']['crash_frames'][1:]))
        moment = last_crashes[0] if last_crashes else row['first_different_control']
        if moment is not None:
            decision_tick = min(2396, 4 * ((moment + 3) // 4))
            for tick in range(max(first+1, moment-54), decision_tick, 2):
                yield shot(tick, 'Watch where each car goes after the restart.', '1×')
            if moment in row['trial']['crash_frames'][1:]:
                scores = row['trial']['pictured_card_scores']
                if row['confirmation']['enabled_at'] == decision_tick:
                    caption = f'The right driver sees {scores[1]} again and can now take the wider line.'
                else:
                    caption = f'The right driver has seen {scores[0]} and {scores[1]}. It keeps waiting for a match.'
            elif moment in row['release']['crash_frames'][1:]:
                caption = 'The left driver crashes again. The right car is still on its second life.'
            else:
                caption = 'This is the first frame where the drivers chose different controls.'
            for _ in range(20):
                yield shot(decision_tick, caption, 'Paused')
        finish = shot(2396, 'Each score below is the most points earned in one life.', 'Finish', True)
        for _ in range(32):
            yield finish
    image, draw = page('16 new roads', 'Two minutes per driver on each road. Add up the best score from each run.')
    for x, role, label in ((30, 'release', 'Switch after one crash'), (510, 'trial', 'Wait for two matching scores')):
        total = fresh['totals'][role]
        text(draw, (x, 153), label, 25, bold=True)
        text(draw, (x, 237), f"{total['best_life']:,} points", 44, ACCENT, bold=True)
        text(draw, (x, 313), f"{total['crashes']} crashes", 31)
    count = len(fresh['enabled_wider_steering'])
    text(draw, (30, 464), f'The second matching score appeared on {count} of these 16 roads.', 24, MUTED)
    for _ in range(46):
        yield image


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x590','-r',str(FPS),
           '-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p',
           '-movflags','+faststart',str(args.output)]
    report = json.loads((HERE / 'results.json').read_bytes())
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for frame in scenes(args.root, report):
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit('Video encoding failed')

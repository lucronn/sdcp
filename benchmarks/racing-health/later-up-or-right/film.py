"""Render both reciprocal steering trials from the original Linux camera clocks."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def render(root, output):
    result = json.loads((HERE / 'results.json').read_bytes())
    targets = json.loads((HERE / 'choices.json').read_bytes())
    repeats = json.loads((HERE / 'repeats.json').read_bytes()) if (HERE / 'repeats.json').exists() else []
    scenes = []
    table = []
    for road, target in targets.items():
        cameras, rows = [], []
        for mode in ('control', 'exchange'):
            case = road + '-' + mode
            attempt = ('repeat/' if case in repeats else 'first/') + case
            folder = root / attempt
            cameras.append(Camera(folder / (case + '-trial')))
            rows.append(result['attempts'][attempt])
        crash = rows[0]['trial']['race']['crash_frames']
        event = crash[0] if crash else target['frame'] + 80
        common = cameras[0].frames.keys() & cameras[1].frames.keys()
        clock = min(
            (f for f in common if all(i in common for i in range(f, f + 80))),
            key=lambda f: abs(f - (event - 40)),
        )
        scenes.append((road, target, cameras, rows, clock))
        for role in ('release', 'trial'):
            data = [pair[role]['race'] for pair in rows]
            table.append((target['seed'], role, data))
    encoder = [
        'ffmpeg',
        '-v',
        'error',
        '-y',
        '-f',
        'rawvideo',
        '-pix_fmt',
        'rgb24',
        '-s',
        '1280x720',
        '-r',
        str(FPS),
        '-i',
        '-',
        '-an',
        '-c:v',
        'libx264',
        '-crf',
        '19',
        '-pix_fmt',
        'yuv420p',
        '-movflags',
        '+faststart',
        str(output),
    ]
    with subprocess.Popen(encoder, stdin=subprocess.PIPE) as proc:
        for i in range(24 * FPS):
            board = Image.new('RGB', (1280, 720), PAPER)
            d = ImageDraw.Draw(board)
            if i < 16 * FPS:
                scene, frame = divmod(i, 8 * FPS)
                road, target, cameras, rows, start = scenes[scene]
                early = frame < 4 * FPS
                tick = target['frame'] - 14 + frame // 2 if early else start + frame - 4 * FPS
                title = (
                    'Steer up or hold right?' if road == 'timing3' else 'Return left now or wait one tick?'
                )
                text(d, 44, 26, title, 48, bold=True)
                text(
                    d,
                    45,
                    103,
                    f'Road {target["seed"]}   /   Game clock {tick / FPS:.2f} s   /   '
                    + ('Half speed' if early else 'Original speed'),
                    26,
                    MUTED,
                )
                for j, (cam, pair, label) in enumerate(
                    zip(cameras, rows, ('Wider driver', 'Same driver, one reply exchanged'), strict=True)
                ):
                    x = 80 + 610 * j
                    text(d, x, 168, label, 27, bold=True)
                    board.paste(cam.at(tick, 394), (x + 24, 213))
                    if early:
                        keys = target['trial' if j == 0 else 'release']['keys']
                        desc = ' · '.join(
                            '+'.join(k.removeprefix('Arrow') for k in step) or 'Wait' for step in keys
                        )
                    else:
                        data = pair['trial']['race']
                        n = len(data['crash_frames'])
                        desc = f'{data["best"]} points · {n} crash' + ('' if n == 1 else 'es')
                    text(d, x + 24, 634, desc, 26, GREEN if j else INK, True)
            else:
                text(d, 42, 28, 'What did one changed reply buy?', 47, bold=True)
                text(
                    d,
                    45,
                    100,
                    'Two minutes per driver. Points are the best score shown in one life.',
                    25,
                    MUTED,
                )
                for x, s in [(46, 'Road'), (272, 'Driver'), (515, 'Usual reply'), (885, 'Exchanged reply')]:
                    text(d, x, 199, s, 29, MUTED, True)
                for idx, (seed, role, pairs) in enumerate(table):
                    y = 277 + 91 * idx
                    text(d, 46, y, str(seed), 29, bold=True)
                    text(d, 272, y, 'Released' if role == 'release' else 'Wider', 29, bold=True)
                    for x, data in zip((515, 885), pairs, strict=True):
                        n = len(data['crash_frames'])
                        text(d, x, y, f'{data["best"]} pts · {n} crash' + ('' if n == 1 else 'es'), 26)
                eligible = all(c['eligible'] for c in result['conclusions'].values())
                text(
                    d,
                    45,
                    658,
                    'All scored runs returned 599 decisions.'
                    if eligible
                    else 'See the recorded clocks for incomplete comparisons.',
                    22,
                    MUTED,
                )
            proc.stdin.write(board.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.recordings.resolve(), args.output.resolve())

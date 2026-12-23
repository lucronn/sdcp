"""Render the two registered timing comparisons from their native camera archives."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'last-clear-turn'))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text

STRATEGIES = (
    ('release-release', 'Normal throughout'),
    ('trial-release', 'Extra only early'),
    ('release-trial', 'Extra only late'),
    ('trial-trial', 'Extra throughout'),
)


def camera(root, road, strategy):
    early, late = strategy.split('-')
    case = road + ('-control' if early == late else '-switch')
    folder = root / 'repeat' / case
    if not folder.is_dir():
        folder = root / 'first' / case
    return Camera(folder / (case + '-' + early))


def render(root, output):
    scores = json.loads((HERE / 'results.json').read_bytes())['conclusions']
    cuts = json.loads((HERE / 'cutoffs.json').read_bytes())
    assert all(row['eligible'] for row in scores.values())
    cams = {road: {key: camera(root, road, key) for key, _ in STRATEGIES} for road in scores}
    command = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', '1280x720', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264',
               '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(28 * FPS):
            page = Image.new('RGB', (1280, 720), PAPER)
            d = ImageDraw.Draw(page)
            if frame < 11 * FPS:
                tick = 65 + frame // 2
                text(d, 44, 35, 'Which turns needed an extra pixel?', 47, bold=True)
                text(d, 46, 108, 'Road 669952. The early window ends at 4.80 seconds.', 28, MUTED)
                for i, (key, label) in enumerate(STRATEGIES):
                    x = 44 + 303*i
                    text(d, x, 193, label, 25, bold=True)
                    page.paste(cams['open6'][key].at(tick, 273), (x, 244))
                    row = scores['open6']['combinations'][key]
                    if row['crashes']:
                        detail = f"First crash at {row['first_end']/FPS:.2f} s"
                    else:
                        detail = 'Clean for 120 s'
                    text(d, x, 552, detail, 23, GREEN if not row['crashes'] else INK, True)
                text(d, 46, 643, f'Race clock   {tick/FPS:.2f} s     |     Half speed', 25, MUTED)
            elif frame < 19 * FPS:
                tick = cuts['o']['frame'] - 40 + (frame - 11*FPS)//2
                text(d, 44, 32, 'Same score, different positions', 47, bold=True)
                text(d, 46, 104, 'Road 467903. Both cars had 256 points at 48.00 seconds.', 28, MUTED)
                for i, (key, label) in enumerate((STRATEGIES[0], STRATEGIES[3])):
                    x = 153 + 596*i
                    text(d, x, 174, label, 29, bold=True)
                    page.paste(cams['o'][key].at(tick, 365), (x, 222))
                text(d, 46, 644, f'Race clock   {tick/FPS:.2f} s     |     Half speed', 25, MUTED)
            else:
                text(d, 45, 35, 'Eight two-minute finishes', 48, bold=True)
                text(d, 47, 109, 'Each cell shows the best score in one life and the number of crashes.', 26, MUTED)
                for x, label in ((52, 'Clearance rule'), (604, 'Road 669952'), (932, 'Road 467903')):
                    text(d, x, 198, label, 29, MUTED, True)
                for i, (key, label) in enumerate(STRATEGIES):
                    y = 277 + 76*i
                    text(d, 52, y, label, 33, bold=True)
                    for x, road in ((604, 'open6'), (932, 'o')):
                        row = scores[road]['combinations'][key]
                        text(d, x, y, f"{row['best']}   /   {row['crashes']}", 32,
                             GREEN if not row['crashes'] else INK, True)
                text(d, 52, 644, 'Early ends at 4.80 s on road 669952 and 48.00 s on road 467903.', 24, MUTED)
            encoder.stdin.write(page.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoder failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.root, args.output)

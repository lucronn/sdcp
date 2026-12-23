"""Render a synchronized comparison from the cameras retained by the two-road pilot."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / 'site/fonts'
BG, TEXT, MUTED = '#15242b', '#f3f5ee', '#c3d1ce'
ACCENT = '#a5e3ac'
FPS = 10


class Camera:
    def __init__(self, root, road, role, result):
        self.race = root / road / f'{road}-{role}'
        self.crashes = result['crash_frames']
        self.best = result['best_life']
        self.hashes = {}
        for line in (self.race / 'packets.jsonl').read_bytes().splitlines():
            for elapsed, picture in json.loads(line)['frames']:
                self.hashes[round(elapsed * 20)] = picture

    @lru_cache(maxsize=4)
    def image(self, tick):
        with Image.open(self.race / 'pictures' / (self.hashes[tick] + '.jpg')) as jpeg:
            # Remove only the 640-pixel organizer camera's white outer margin.
            assert jpeg.size == (640, 640)
            return jpeg.crop((60, 60, 580, 580)).resize((388, 388), Image.Resampling.LANCZOS)


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), size)


def frame(cameras, tick, title, caption, speed, *, final=False):
    image = Image.new('RGB', (864, 578), BG)
    draw = ImageDraw.Draw(image)
    def label(x, y, value, size=19, color=TEXT, bold=False):
        draw.text((x, y), value, font=font(size, bold), fill=color)
    label(28, 16, title, 28, bold=True)
    label(28, 55, caption, 19, MUTED)
    for camera, x, name in zip(cameras, (28, 448), ('Contest notebook', 'Wider steering after a crash'), strict=True):
        label(x, 105, name, 22, bold=True)
        image.paste(camera.image(tick), (x, 144))
        count = bisect_right(camera.crashes, tick)
        metric = f'Best score {camera.best}   ·   ' if final else ''
        label(x, 537, f'{metric}{count} crash' + ('' if count == 1 else 'es'), 19, ACCENT)
    clock = f'{tick / 20:.1f} s    {speed}'
    draw.text((836, 35), clock, anchor='ra', font=font(19), fill=MUTED)
    return image


def scenes(rows):
    first = rows['open6']['release']['first_result_decision']['frame']
    for tick in range(2, first, 2):
        yield 'open6', tick, 'Off Line · First attempt', 'Both drivers start with the same steering.', '1×', False
    for _ in range(14):
        yield 'open6', first, 'The first crash', 'Both scorecards show the same result. The right driver can now change its line.', 'Paused', False
    for tick in range(first, 272, 2):
        yield 'open6', tick, 'Off Line · Second attempt', 'Same road, same obstacles. Watch what happens on the next pass.', '1×', False
    for tick in range(272, 2397, 20):
        yield 'open6', tick, 'The rest of the two-minute race', 'The counter below each camera follows its actual crashes.', '10×', False
    for _ in range(29):
        yield 'open6', 2396, 'Two minutes on the problem road', 'Best score is the most points earned in a single life.', 'Paused', True
    for tick in range(2240, 2397, 4):
        yield 'height7', tick, 'A second road · Clean finish check', 'On this road the previous wider driver had spoiled a clean finish.', '2×', False
    for _ in range(26):
        yield 'height7', 2396, 'Two minutes on the clean road', 'Every recorded picture and steering decision matched here.', 'Paused', True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    rows = json.loads((HERE / 'results.json').read_bytes())
    assert rows['height7']['first_different_image'] is None and rows['height7']['first_different_control'] is None
    cameras = {road: [Camera(args.root, road, role, row[role]) for role in ('release', 'trial')]
               for road, row in rows.items()}
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', '864x578', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'fast',
           '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(args.output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for road, tick, title, caption, speed, final in scenes(rows):
            encoder.stdin.write(frame(cameras[road], tick, title, caption, speed, final=final).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise SystemExit('Video encoding failed')

"""Show actual five-row samples from the measured players' original game camera."""
from argparse import ArgumentParser
from contextlib import ExitStack
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import packets, source_path

WIDTH, HEIGHT, FPS = 1120, 650, 20
PAPER, INK, GREEN = '#f5f3eb', '#172c28', '#07634b'
LIME = (62, 255, 112)


def frame_samples(obs, player, catalog):
    import paddle

    active = False
    side = None
    choices = []
    picture, limits, scan = paddle.court_picture, paddle.rail_limits, paddle.scanline_edges

    def current(jpeg, orientation, *args, **kwargs):
        nonlocal active, side
        active, side = jpeg == obs.image, orientation
        try:
            return picture(jpeg, orientation, *args, **kwargs)
        finally:
            active = False

    def measured(gray, guard):
        if not active:
            return limits(gray, guard)
        calls = []

        def record(band, width, rows, threshold):
            edges = scan(band, width, rows, threshold)
            assert edges == paddle.portable_rail_edges(band, width)
            calls.append((band, edges))
            return edges

        with patch.object(paddle, 'scanline_edges', record):
            pair = limits(gray, guard)
        if calls:
            (band, edges), = calls
            bottom = round(guard.y - guard.height)
            top = max(0, bottom - round(1.5 * guard.width))
            indices = Image.new('I', (1, bottom - top))
            indices.putdata(list(range(top, bottom)))
            rows = tuple(indices.resize((1, 5), Image.Resampling.NEAREST).getdata())
            expected = b''.join(gray.crop((0, y, gray.width, y+1)).tobytes() for y in rows)
            assert expected == band
            choices.append((pair is not None, guard.y, side, gray.size, rows, band, edges))
        return pair

    with ExitStack() as stack:
        stack.enter_context(patch.object(paddle, 'court_picture', current))
        stack.enter_context(patch.object(paddle, 'rail_limits', measured))
        player.step(obs, catalog)
    return max(choices, key=lambda c: (c[0], c[1])) if choices else None


def panels(photo, sample):
    photo = photo.copy()
    if sample is None:
        return photo, None, 'No five-row check on this turn'
    paired, _, side, (width, height), rows, band, edges = sample
    overlay = Image.new('L', (width, height))
    draw = ImageDraw.Draw(overlay)
    for y in rows:
        for x in range(0, width, 5):
            draw.line((x, y, min(x + 2, width - 1), y), fill=250)
    if side in ('left','top'):
        overlay = overlay.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if side in ('left','right'):
        overlay = overlay.transpose(Image.Transpose.TRANSPOSE)
    photo.paste(LIME, mask=overlay.resize(photo.size, Image.Resampling.NEAREST))
    band_image = Image.frombytes('L', (width, 5), band).resize((484, 145), Image.Resampling.NEAREST).convert('RGB')
    panel = Image.new('RGB', (484, 163), '#22342d')
    panel.paste(band_image, (0, 9))
    marks = ImageDraw.Draw(panel)
    for center, sign in edges:
        x = round((center + 0.5) * 484 / width - 0.5)
        marks.line((x, 0, x, 7), fill=LIME, width=2)
        marks.line((x, 155, x, 162), fill=LIME, width=2)
    result = f'{len(edges)} shared edge runs. ' + ('A pair of rails fits.' if paired else 'No pair of rails fits.')
    return photo, panel, result


def film(source, kit, archive, timing_file, output):
    source_path(source, kit)
    from agent import Agent

    timing = json.loads(timing_file.read_bytes())['cases']
    fonts = HERE.parents[3]/'site/fonts'
    def font(size, bold=False):
        return ImageFont.truetype(str(fonts / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), size)
    title, heading, label, small = font(40, True), font(29, True), font(23), font(21)
    output.parent.mkdir(exist_ok=True, parents=True)
    cmd = ['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
           '-s',f'{WIDTH}x{HEIGHT}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264',
           '-pix_fmt','yuv420p','-crf','18','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ff:
        for game, case, start in (('Breakout','trial-a',300), ('Pong','trial-b',104)):
            player = Agent()
            observations, tools = packets(archive / (case+'.tar.xz'))
            shown = 0
            for obs in observations:
                if obs.frame < start:
                    player.step(obs, tools)
                    continue
                if obs.frame >= start + 100:
                    break
                sample = frame_samples(obs, player, tools)
                with Image.open(BytesIO(obs.image)) as source_photo:
                    photo, band, result = panels(source_photo.convert('RGB'), sample)
                canvas = Image.new('RGB', (WIDTH, HEIGHT), PAPER)
                d = ImageDraw.Draw(canvas)
                d.text((30,20), game + '  /  Checking the court walls', font=title, fill=INK)
                d.text((32,82), 'Both readers checked the same five rows from the game camera.', font=label, fill=INK)
                d.text((32,137), f'Camera at {obs.elapsed_s:.1f} s', font=heading, fill=INK)
                d.text((585,137), 'Five rows, enlarged', font=heading, fill=GREEN)
                d.rectangle((32,188,545,466), fill='#22342d')
                photo = ImageOps.contain(photo, (505,274), Image.Resampling.NEAREST)
                canvas.paste(photo, (32+(514-photo.width)//2,188+(278-photo.height)//2))
                if band is not None:
                    canvas.paste(band, (585,228))
                d.text((585,410), result, font=small, fill=GREEN)
                d.text((32,499), 'CPU for all 149 decisions on Mac', font=heading, fill=INK)
                times = timing[case]['medians_ms']
                d.text((32,560), f"Previous reader   {times['previous']:.0f} ms", font=heading, fill=INK)
                d.text((585,560), f"New reader   {times['trial']:.0f} ms", font=heading, fill=GREEN)
                for _ in range(4):
                    ff.stdin.write(canvas.tobytes())
                shown += 1
            assert shown == 25
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('source','kit','archive','timing','output'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    film(a.source,a.kit,a.archive,a.timing,a.output)

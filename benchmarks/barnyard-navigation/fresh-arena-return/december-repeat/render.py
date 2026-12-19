"""Render a timed excerpt from the independent public spectator, with a crop of the crate."""
from bisect import bisect_right
from io import BytesIO
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont

from check import HERE, spectator


def font(size):
    for path in ('DejaVuSans.ttf', '/System/Library/Fonts/Supplemental/Arial.ttf'):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render():
    frames, pictures = spectator['read'](HERE / 'spectator.tar.xz')
    data = json.loads((HERE / 'results.json').read_bytes())
    samples = data['viewer']['samples']
    ticks = [row['ns'] for row in frames]
    start = ticks[samples[0]['frame']] - 2_500_000_000
    end = min(ticks[-1], ticks[samples[-1]['frame']] + 1_300_000_000)
    headings = ('Starting view', 'Starting view', 'After stepping right', 'After one left correction', 'Keys released')
    subtitle = font(22)
    heading = font(30)
    framefont = font(16)
    width, height, fps = 1104, 552, 25
    cmd = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
           '-video_size', f'{width}x{height}', '-framerate', str(fps), '-i', 'pipe:0',
           '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an',
           str(HERE / 'replay.mp4')]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for tick in range(start, end, 1_000_000_000 // fps):
            idx = bisect_right(ticks, tick) - 1
            source = Image.open(BytesIO(pictures[frames[idx]['picture']])).convert('RGB')
            canvas = Image.new('RGB', (width, height), '#14171b')
            draw = ImageDraw.Draw(canvas)
            draw.text((18, 15), 'Magadeath  /  Recovering the starting view', font=heading, fill='white')
            canvas.paste(source.resize((768, 432), Image.Resampling.LANCZOS), (18, 74))
            observed = [j for j, s in enumerate(samples) if s['frame'] <= idx]
            draw.text((804, 75), 'Crate detail', font=subtitle, fill='white')
            # Fixed box in spectator coordinates. The white tick stays at the starting x.
            inset = source.crop((494, 363, 622, 427)).resize((280, 140), Image.Resampling.NEAREST)
            canvas.paste(inset, (804, 122))
            draw.line((944, 124, 944, 141), fill='white', width=3)
            draw.line((944, 246, 944, 261), fill='white', width=3)
            if observed:
                j = observed[-1]
                delta = samples[j]['x'] - samples[0]['x']
                draw.text((804, 272), 'Last measured position', font=framefont, fill='#bac7cb')
                draw.text((804, 300), headings[j], font=subtitle, fill='white')
                label = 'Reference position' if j < 2 else f'{abs(delta)} px left of start'
                draw.text((804, 340), label, font=subtitle, fill='#aed9ca')
            else:
                draw.text((804, 289), 'Respawning', font=subtitle, fill='white')
            draw.text((18, 519), 'VPS spectator recording   /   Original speed', font=framefont, fill='#bac7cb')
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError('FFmpeg did not finish the replay')


if __name__ == '__main__':
    render()

"""Play the actual organizer pictures with the two measured participant CPU clocks."""
from pathlib import Path
from statistics import median
import subprocess
import sys

from PIL import Image, ImageDraw

from summarize import HERE, ROLES, lines, read
from records import photo, timeline
from film import text, GREEN, INK, MUTED, PAPER


def render(root, output):
    report = read(HERE / 'results.json')
    assert report['gates']['controls'] and report['gates']['frames']
    pictures = timeline(root / 'trial')[1]
    times = {r: lines(root / r / 'decision-timings.jsonl') for r in ROLES}
    command = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720',
               '-r', '20', '-i', '-', '-an', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p',
               '-movflags', '+faststart', str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index in range(400):
            tick = min(1196, 1 + index * 4)
            canvas = Image.new('RGB', (1280, 720), PAPER)
            draw = ImageDraw.Draw(canvas)
            text(draw, (40, 24), 'How long does an identical move take?', 44, True)
            text(draw, (42, 86), 'One minute of Hextris on Ubuntu, replayed at 4× speed.', 25, color=MUTED)
            camera = photo(root / 'trial/pictures', pictures[tick]).resize((582, 510), Image.Resampling.LANCZOS)
            canvas.paste(camera, (40, 139))
            text(draw, (42, 665), f'Game clock   {tick / 20:04.1f} s', 24, True)
            text(draw, (662, 160), 'CPU per decision', 35, True)
            text(draw, (664, 211), 'Median of completed decisions so far', 22, color=MUTED)
            elapsed = {r: [v['agent_thread_cpu_ns'] / 1e6 for v in times[r] if v['frame'] <= tick] for r in ROLES}
            medians = {r: median(v) for r, v in elapsed.items() if v}
            scale = max(medians.values(), default=1)
            for role, label, y, color in [('release', 'Released reader', 286, INK), ('trial', 'Revised reader', 411, GREEN)]:
                text(draw, (664, y), label, 27, True, color)
                draw.rounded_rectangle((665, y + 45, 1070, y + 62), radius=8, fill='#d9ded5')
                if role in medians:
                    ms = medians[role]
                    length = max(1, round(405 * ms / scale))
                    draw.rounded_rectangle((665, y + 45, 665 + length, y + 62), radius=8, fill=color)
                    text(draw, (1088, y + 32), f'{ms:.2f} ms', 29, True, color)
            if index >= 300:
                text(draw, (664, 535), '299 identical decisions', 30, True)
                text(draw, (664, 582), '1,196 identical camera frames', 28, True)
            text(draw, (664, 666), 'Stock practice organizer · Hextris', 19, color=MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('ffmpeg failed')


if __name__ == '__main__':
    render(Path(sys.argv[1]), Path(sys.argv[2]))

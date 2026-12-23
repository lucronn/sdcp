"""Render the original score pixels and the two recorded Linux race cameras."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'successive-obstacles'))
from obstacle_film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def caption(draw, x, y, value, size=27, color=INK, bold=False):
    text(draw, x, y, value, size, color, bold)


def render(previous, races, players, output, mac_folder=None):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent

    evidence = json.loads((HERE / 'score-pictures.json').read_bytes())
    scores = json.loads((HERE / 'results.json').read_bytes())['roads']
    mac = json.loads((HERE / 'mac-f.json').read_bytes())['mac_scores']
    cameras = {role: Camera(races, 'o', role) for role in ('release', 'trial')}
    mac_folder = mac_folder or races / 'mac-f'
    mac_cameras = {role: Camera(mac_folder.parent, mac_folder.name, role, course='f')
                   for role in ('release', 'trial')}
    first_crash = json.loads((mac_folder / 'release-audit.json').read_bytes())['crash_frames'][0]
    common = set(cameras['release'].frames) & set(cameras['trial'].frames)
    wanted_start = max(1, scores['o']['release']['crash_frames'][0] - 64)
    start = min((tick for tick in common if set(range(tick, tick+160)) <= common),
                key=lambda tick: (abs(tick-wanted_start), tick))
    archive = previous / 'f-repeat' / 'f-trial'
    historical = {}
    for line in (archive / 'packets.jsonl').read_bytes().splitlines():
        historical.update({round(t*FPS): key for t, key in json.loads(line)['frames']})
    assert historical[256] == evidence['linux']['image']
    raw = (archive / 'pictures' / (historical[256] + '.jpg')).read_bytes()
    assert sha256(raw).hexdigest() == historical[256]
    diagnosis = agent.track_image(raw)
    original = agent.race_colors(diagnosis).pickups
    revised = agent.race_pickups_under_score(original)
    box = (4, 7, 42, 27)
    square = (82, 139, 99, 156)

    def zoom(picture, region, scale):
        patch = picture.crop(region)
        return patch.resize((patch.width * scale, patch.height * scale), Image.Resampling.NEAREST)

    def painted(mask):
        return ImageOps.colorize(mask, '#252d29', '#84e4b2')

    command = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
               '-s', '1280x720', '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264',
               '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(34*FPS):
            canvas = Image.new('RGB', (1280, 720), PAPER)
            draw = ImageDraw.Draw(canvas)
            seconds = frame / FPS
            if seconds < 7:
                tick = min(256, 176 + frame)
                scene = agent.track_image((archive / 'pictures' / (historical[tick] + '.jpg')).read_bytes())
                caption(draw, 48, 34, 'The scoreboard was steering the racer', 48, bold=True)
                caption(draw, 51, 105, 'Earlier Linux trial on road F', 28, MUTED)
                visible = scene.resize((480, 480), Image.Resampling.NEAREST)
                canvas.paste(visible, (60, 171))
                caption(draw, 630, 188, 'Score counter', 30, bold=True)
                canvas.paste(zoom(scene, box, 10), (630, 247))
                caption(draw, 632, 492, 'The score and the health refills', 29)
                caption(draw, 632, 535, 'are the same shade of blue.', 29)
                caption(draw, 61, 663, f'{tick / FPS:.2f} s', 24, MUTED)
            elif seconds < 14:
                caption(draw, 48, 33, 'Which blue pixels count as health?', 46, bold=True)
                caption(draw, 50, 102, 'One real camera frame at 12.8 seconds', 26, MUTED)
                for x, title, panel in ((50, 'Camera', diagnosis), (467, 'Earlier reader', painted(original)),
                                        (882, 'Trial reader', painted(revised))):
                    caption(draw, x, 171, title, 27, bold=True)
                    canvas.paste(zoom(panel, box, 8), (x, 228))
                    canvas.paste(zoom(panel, square, 7), (x, 459))
                caption(draw, 50, 403, 'Score counter', 24, MUTED)
                caption(draw, 467, 403, '71 false pixels', 24)
                caption(draw, 882, 403, '0 false pixels', 24, GREEN, True)
                caption(draw, 50, 595, 'Real refill', 24, MUTED)
                caption(draw, 467, 595, '57 pixels', 24)
                caption(draw, 882, 595, '57 pixels', 24, GREEN, True)
            elif seconds < 28:
                if seconds < 20:
                    tick = first_crash - 60 + frame - 14*FPS
                    chosen = mac_cameras
                    title = 'Mac F, the first crash'
                    detail = 'Release and trial on the same road'
                else:
                    tick = start + frame - 20*FPS
                    chosen = cameras
                    title = 'Linux road O, the first crash on a new course'
                    detail = 'First Linux attempts'
                caption(draw, 48, 31, title, 43, bold=True)
                for x, role, title in ((80, 'release', 'Released driver'), (694, 'trial', 'Trial driver')):
                    caption(draw, x, 111, title, 29, GREEN if role=='trial' else INK, True)
                    canvas.paste(chosen[role].at(tick), (x, 157))
                caption(draw, 81, 681, f'{detail}  ·  {tick / FPS:.2f} seconds into each race', 23, MUTED)
            else:
                caption(draw, 53, 39, 'What happened in the races?', 47, bold=True)
                caption(draw, 55, 114, 'Best score pictured in one life. Mac F uses the previously recorded release run.', 26, MUTED)
                for x, label in ((61, 'Course'), (375, 'Release points'), (685, 'Trial points'), (955, 'Crashes')):
                    caption(draw, x, 204, label, 25, MUTED, True)
                for index, name in enumerate(('f','e','stock','o','p','mac-f')):
                    rows = mac if name == 'mac-f' else scores[name]
                    a, b = rows['release'], rows['trial']
                    y = 260 + 61*index
                    title = {'f':'F · Linux', 'stock':'Standard', 'o':'O · new', 'p':'P · new',
                             'mac-f':'F · Mac'}.get(name, name.upper())
                    for x, value in ((60, title), (375, str(a['best'])), (687, str(b['best'])),
                                     (955, f"{a['crashes']}   /   {b['crashes']}")):
                        caption(draw, x, y, value, 32, bold=True)
                caption(draw, 62, 663, 'Two minutes per run. Standard racing ran for 30 seconds.', 25, MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Failed to encode the recorded race comparison')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('previous', 'races', 'players', 'output'):
        cli.add_argument(name, type=Path)
    cli.add_argument('--mac', type=Path, help='Supplemental Mac pair directory')
    args = cli.parse_args()
    render(args.previous, args.races, args.players, args.output, args.mac)

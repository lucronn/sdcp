"""Render the observed refill decision and the actual cameras from the three-way course test."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'successive-obstacles'))
from obstacle_film import Camera, FPS, GREEN, INK, MUTED, PAPER, text

ROLES = ('release', 'reader', 'trial')
NAMES = ('Released driver', 'Refill reader', 'Revised driver')


def window(cameras, desired, length):
    common = set.intersection(*(set(camera.frames) for camera in cameras))
    return min((tick for tick in common if all(t in common for t in range(tick, tick+length))),
               key=lambda tick: (abs(tick-desired), tick))


def draw_race(canvas, draw, cameras, tick, title, description):
    text(draw, 45, 34, title, 45, bold=True)
    text(draw, 47, 107, description, 25, MUTED)
    for index, (label, camera) in enumerate(zip(NAMES, cameras)):
        x = 42 + index*406
        text(draw, x, 197, label, 28, GREEN if index==2 else INK, True)
        canvas.paste(camera.at(tick).resize((380,380), Image.Resampling.NEAREST), (x, 257))
    text(draw, 45, 665, f'{tick/FPS:.2f} seconds into each race', 24, MUTED)


def render(root, previous, players, output):
    sys.path[:0] = [str(players / 'trial'), str(players / 'kit')]
    import agent
    results = json.loads((HERE / 'results.json').read_bytes())
    decisions = json.loads((HERE / 'detour.json').read_bytes())
    e = [Camera(root, 'e', role) for role in ROLES]
    s = [Camera(root, 's', role) for role in ROLES]
    e_start = window(e, 424, 7*FPS)
    second_crash = results['roads']['s']['release']['crash_frames'][1]
    s_start = window(s, second_crash - 3*FPS, 7*FPS)
    sample = next(row for row in decisions if row['frame']==484 and row['road']=='e')
    raw = (previous / 'e' / 'e-trial' / 'pictures' / (sample['image']+'.jpg')).read_bytes()
    assert sha256(raw).hexdigest() == sample['image']
    board = agent.track_image(raw).resize((474,474), Image.Resampling.NEAREST)
    # These are the measured original pixels from the archived square intervention.
    evidence = json.loads((HERE.parent/'pictured-refills/e-detour.json').read_bytes())[1]
    box, = [row['box'] for row in evidence['square_checks'] if row['without']==[0]*4]
    scale = board.width / 256
    rect = [round(x*scale) for x in box]
    overlay = ImageDraw.Draw(board)
    overlay.rectangle((rect[0]-4, rect[1]-4, rect[2]+4, rect[3]+4), outline='#9a1b46', width=3)
    command = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
               '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','20','-pix_fmt','yuv420p',
               '-movflags','+faststart',str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in range(30*FPS):
            canvas = Image.new('RGB',(1280,720),PAPER)
            draw = ImageDraw.Draw(canvas)
            if frame < 8*FPS:
                text(draw, 48, 34, 'Is that refill worth leaving the stripe?', 46, bold=True)
                text(draw, 49, 105, 'Original road E camera at 24.20 seconds', 26, MUTED)
                canvas.paste(board, (57,180))
                text(draw, 586, 211, '77% health', 54, GREEN, True)
                text(draw, 589, 308, 'Refill reader', 25, MUTED)
                text(draw, 589, 352, 'Steer left for four frames', 34, bold=True)
                text(draw, 589, 449, 'Revised driver, same picture', 25, MUTED)
                text(draw, 589, 493, 'Wait for four frames', 34, bold=True)
                text(draw, 589, 575, 'Four frames are 0.2 seconds of play.', 24, INK)
                text(draw, 589, 619, 'At 42% health both drivers pursued a refill.', 24, INK)
            elif frame < 15*FPS:
                draw_race(canvas, draw, e, e_start + frame - 8*FPS, 'Road E, three drivers',
                          'First Linux runs on the course where the earlier reader lost three points.')
            elif frame < 22*FPS:
                draw_race(canvas, draw, s, s_start + frame - 15*FPS, 'A crash on an unseen road',
                          'Road S. The release crashed seven times. Each newer driver crashed once.')
            else:
                text(draw, 50, 31, 'Eight courses, three drivers', 45, bold=True)
                text(draw, 52, 98, 'Each cell gives the best pictured score in one life and the number of crashes.', 25, MUTED)
                cols = (54,365,670,957)
                for x, label in zip(cols, ('Course', *NAMES)):
                    text(draw, x, 163, label, 26, MUTED, True)
                for index, road in enumerate(('e','f','o','p','stock','q','r','s')):
                    group = results['roads'][road]
                    label = 'Standard' if road=='stock' else road.upper()+(' · new' if road in 'qrs' else '')
                    y = 222 + 50*index
                    text(draw, cols[0], y, label, 28, bold=True)
                    for x, role in zip(cols[1:], ROLES):
                        row = group[role]
                        text(draw, x, y, f"{row['best']}  /  {row['crashes']}", 28, bold=True)
                text(draw, 55, 666, 'Two minutes per run. Standard racing ran for 30 seconds.', 23, MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Failed to encode racing footage')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('races','previous','players','output'):
        cli.add_argument(name, type=Path)
    a = cli.parse_args()
    render(a.races, a.previous, a.players, a.output)

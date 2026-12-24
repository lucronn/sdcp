"""Make the comparison film from the portable organizer recordings and the measured clocks."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / 'site/fonts'
BG, INK, DIM, ACCENT, PRIOR = '#102328', '#f4f4e9', '#c0cecc', '#82e1ba', '#ffb785'


def label(draw, xy, text, size, color=INK, bold=False):
    font = ImageFont.truetype(str(FONTS / ('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), size)
    draw.text(xy, text, font=font, fill=color, anchor='lt')


def photos(root, name, size, crop=None):
    from practice_replay import episodes, turns
    _, ((run, folder),) = episodes(root / name)
    frames = {}
    for _, row, jpeg in turns(run, folder):
        if name == 'board' and row['frame'] > 68:
            break
        with Image.open(BytesIO(jpeg)) as picture:
            if crop is not None:
                picture = picture.crop(crop)
            frames[row['frame']] = ImageOps.contain(picture.convert('RGB'), size, Image.Resampling.LANCZOS)
    return frames


def make(root, output):
    maze = photos(root, 'maze', (663, 435))
    crop = (239, 115, 606, 428)
    board = photos(root, 'board', (608, 424), crop)
    measured = json.loads((HERE / 'mac-maze.json').read_bytes())
    split = json.loads((HERE / 'mac-board.json').read_bytes())
    seconds = [test['wall_seconds'] for test in measured['replays']]
    stop = split['first_difference']
    framerate = 12
    duration = 16
    size = (1280, 720)
    cmd = ['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(framerate),
           '-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(duration * framerate):
            t = i / framerate
            canvas = Image.new('RGB', size, BG)
            draw = ImageDraw.Draw(canvas)
            if t < 7:
                frame = min(596, 4 + 4 * int(t / 6.55 * 148))
                label(draw, (56, 40), 'How fast can I check a revised player?', 50, bold=True)
                label(draw, (58, 108), 'One real maze run recorded every request the notebook received.', 29, DIM)
                pic = maze[frame]
                canvas.paste(pic, (58 + (665-pic.width)//2, 177))
                label(draw, (757, 181), 'Play the maze on Mac', 25, DIM)
                label(draw, (754, 225), f"{measured['ordinary_command_s']:.1f} s", 64, bold=True)
                label(draw, (757, 340), 'Check the recording', 25, DIM)
                label(draw, (754, 383), f'{min(seconds):.1f}–{max(seconds):.1f} s', 58, ACCENT, True)
                label(draw, (757, 495), '149 of 149 moves matched.', 27)
                label(draw, (58, 641), 'Original game camera, sped up. Timings include starting and stopping the notebook.', 24, DIM)
            else:
                split_time = t-7
                frame = 68 if split_time > 2 else min(68, 4+4*int(split_time/2*16))
                decision = frame == 68
                label(draw, (56, 40), 'Where do the two players first disagree?', 49, bold=True)
                label(draw, (58, 110), 'Four-in-a-row  /  same pictured board for both notebooks', 29, DIM)
                pic = board[frame]
                x, y = 86, 184
                canvas.paste(pic, (x,y))
                if decision:
                    for key, color in [('comparison', PRIOR), ('driver', ACCENT)]:
                        point = stop[key]['params']
                        px = x + (point['x'] - crop[0]) * pic.width / (crop[2]-crop[0])
                        half = 24 * pic.width / (crop[2]-crop[0])
                        draw.rounded_rectangle((px-half, y+3, px+half, y+pic.height-3), radius=5,
                                               outline='#253633', width=7)
                        draw.rounded_rectangle((px-half, y+3, px+half, y+pic.height-3), radius=5,
                                               outline=color, width=4)
                    label(draw, (690, 193), 'Move 17', 52, bold=True)
                    label(draw, (691, 285), 'Previous player   ·   column 2', 29, PRIOR, True)
                    label(draw, (691, 345), 'Revised player    ·   column 5', 29, ACCENT, True)
                    label(draw, (691, 460), f"Split found in {split['earlier_replay']['wall_seconds']:.2f} s.", 33)
                    label(draw, (58, 645), 'Replay stopped here. Separate live games confirmed both choices.', 27, DIM)
                else:
                    label(draw, (691, 231), 'The first 16 moves agree.', 34, bold=True)
                    label(draw, (691, 294), 'Both notebooks see the same camera.', 25, DIM)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('FFmpeg did not finish the comparison')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('portable_recordings', type=Path)
    cli.add_argument('installed_source', type=Path)
    cli.add_argument('organizer_sdk', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.installed_source.resolve()), str(args.organizer_sdk.resolve())]
    make(args.portable_recordings, args.output)

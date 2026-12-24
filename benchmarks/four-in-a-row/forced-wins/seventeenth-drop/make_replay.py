"""Replay both original clocks, pausing at their first different click."""
import argparse
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
GAME = HERE.parent.parent
FONTS = GAME.parents[1] / 'site/fonts'
spec = spec_from_file_location('camera_film', GAME / 'film.py')
camera = module_from_spec(spec)
spec.loader.exec_module(camera)
FPS = 20
INK, MUTED, PAPER = '#152521', '#405A50', '#f8f6ef'
ACCENT, OLD = '#087358', '#8a5122'


def text(draw, xy, words, size, color=INK, bold=False):
    file = 'dm-sans-bold.ttf' if bold else 'dm-sans.ttf'
    draw.text(xy, words, font=ImageFont.truetype(str(FONTS / file), size), fill=color, anchor='lt')


def render(root, out):
    report = json.loads((HERE / 'live.json').read_bytes())
    change = report['change']
    judge = json.loads((GAME / 'judge-cameras.json').read_bytes())['development']
    roles = ('release', 'trial')
    tracks = [camera.Track(root / ('development-' + role), judge) for role in roles]
    rows = [json.loads((root / ('development-' + role + '.json')).read_bytes()) for role in roles]
    pivot = change['frame']
    land = max(action['visible_frame'] for action in change['actions'].values())
    finish = max(row['terminal_frame'] for row in rows)
    duration = 20
    args = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720',
            '-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p',
            '-movflags','+faststart',str(out)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for tick in range(duration * FPS):
            seconds = tick / FPS
            if seconds < 3.4:
                frame = max(1,tick)
            elif seconds < 7:
                frame = pivot
            elif seconds < 10:
                frame = min(land, pivot + round((seconds - 7) * 20))
            else:
                frame = min(finish, land + round((seconds - 10) * 20))
            canvas = Image.new('RGB',(1280,720),PAPER)
            d = ImageDraw.Draw(canvas)
            if frame < pivot:
                title = 'This opponent used to hold SDCP to a draw.'
                subtitle = 'Two live games. Same opponent, same opening. SDCP plays the dark discs.'
            elif frame == pivot:
                title = 'Move 17. Which column wins?'
                subtitle = 'Both players see the same picture. Only column 5 can force a win against perfect replies.'
            elif frame < rows[1]['terminal_frame']:
                title = 'The revised player looks further ahead.'
                subtitle = 'It starts its deeper search two discs earlier. The camera and click controls are identical.'
            else:
                title = 'Four dark discs across. A win in 7.3 seconds.'
                subtitle = 'The previous player fills the board and draws at 8.6 seconds.'
            text(d,(50,31),title,47,bold=True)
            text(d,(52,98),subtitle,26,MUTED)
            for i,(role,track,row) in enumerate(zip(roles,tracks,rows,strict=True)):
                x = 51 + 617*i
                shade = (OLD, ACCENT)[i]
                text(d,(x,165),('Previous release','Revised release')[i],35,bold=True)
                actual = min(frame,row['terminal_frame'])
                pic = track.at(actual)
                px,py = x + (555-pic.width)//2, 223
                canvas.paste(pic,(px,py))
                def point(column, board_row):
                    left,top,right,bottom = track.box
                    return (px + (judge['x'][column]-left)*pic.width/(right-left),
                            py + (judge['y'][board_row]-top)*pic.height/(bottom-top))
                action = change['actions'][role]
                column = action['column'] - 1
                if pivot <= frame <= land:
                    disc, = [m for m in row['moves'] if m.get('click_frame') == pivot]
                    cx,cy = point(column,disc['row'])
                    d.ellipse((cx-24,cy-24,cx+24,cy+24),outline='white',width=7)
                    d.ellipse((cx-24,cy-24,cx+24,cy+24),outline=shade,width=4)
                if frame >= row['terminal_frame'] and row['winning_cells']:
                    xy = [point(c,r) for r,c in row['winning_cells']]
                    d.line(xy,fill='white',width=9)
                    d.line(xy,fill=ACCENT,width=5)
                if frame >= row['terminal_frame']:
                    caption = ('Draw','Win')[i] + f"  ·  {actual/20:g} game seconds"
                elif frame >= pivot:
                    caption = f"Move 17  ·  column {column+1}"
                else:
                    caption = f"Game clock  ·  {actual/20:.1f} seconds"
                text(d,(x,625),caption,29,shade,bold=True)
            text(d,(52,681),'Original game camera pictures  ·  Replay pauses on the decision and the finish',21,MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('originals', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    render(a.originals, a.output)

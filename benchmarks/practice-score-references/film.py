"""Render an evidence replay from the three public game archives."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps

from verify import ARCHIVES, HERE, read_json


BG, WHITE, DIM = '#101922', '#f4f1e8', '#b5c3ca'
GOLD, TEAL, PANEL = '#f1bf72', '#76dec6', '#1c2934'
GAMES = ['off_line', 'blarglike', 'cavebots', 'asteroid_capitalist']
LABELS = ['Off Line', 'Blarglike', 'Cavebots', 'Asteroid Capitalist']
FONTS = HERE.parents[1]/'site/fonts'


@lru_cache(maxsize=30)
def font(px, bold):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')), px)


def text(draw, xy, value, size, color=WHITE, bold=False):
    draw.text(xy, value, font=font(size, bold), fill=color, anchor='lt')


def layout(title, subtitle):
    canvas = Image.new('RGB', (1280, 720), BG)
    draw = ImageDraw.Draw(canvas)
    text(draw, (44,32), title, 44, bold=True)
    text(draw, (46,94), subtitle, 23, DIM)
    draw.line((44,136,1236,136),fill='#3d4c55',width=2)
    return canvas, draw


@lru_cache(maxsize=24)
def photo(path, width, height):
    with Image.open(path) as source:
        return ImageOps.contain(source.convert('RGB'), (width, height), Image.Resampling.LANCZOS)


def insert(canvas, box, path):
    x,y,width,height = box
    frame = photo(path, width, height)
    canvas.paste(frame, (x+(width-frame.width)//2, y+(height-frame.height)//2))


def clock(seconds):
    return f'{int(seconds)//60}:{int(seconds)%60:02d}'


def circuit_frame(t, root, scores):
    canvas, draw = layout('Four games wrote zero to the score file.',
                          'The same notebook played each public game for 30 seconds. Here are their opening pictures.')
    frame = 4 + int(t*5)*4
    for i, (game, label) in enumerate(zip(GAMES, LABELS)):
        x, y = 44 + 414*(i%2), 164 + 250*(i//2)
        text(draw, (x,y), label, 19, TEAL, True)
        insert(canvas, (x, y+30, 396, 210), root/'games'/game/'opening'/f'{frame:05d}.jpg')
    text(draw, (894,166), 'After 30 seconds', 26, bold=True)
    for i, (game,label) in enumerate(zip(GAMES,LABELS)):
        row = scores[game]['comparisons']
        reading = row['highest_single_balance'] if game == 'asteroid_capitalist' else row['observed']
        prefix = '≥ ' if reading['lower_bound'] else ''
        amount = {'seconds':'{} s','dollars':'${}','points':'{} pts'}[scores[game]['unit']].format(reading['value'])
        text(draw, (894,229+i*87), label, 18, DIM)
        text(draw, (894,257+i*87), prefix+amount, 31, bold=True)
    text(draw, (44,673), f'Game clock  {clock(frame/20)}', 18, DIM)
    return canvas


def flight_frame(root, episode, reference):
    canvas, draw = layout('The flight balance reset four times.',
                          'Each bar is one corroborated balance from the archived ten-minute flight.')
    x, width = 150, 570
    draw.line((x+width,172,x+width,536),fill=GOLD,width=2)
    text(draw, (x+width-128,154), f'${reference:,} reference', 18, GOLD)
    legs = episode['flight_earnings']['legs']
    balances = []
    for i, leg in enumerate(legs):
        v = leg['result_cash'] if leg['result_cash'] is not None else leg['confirmed_peak']
        balances.append(v)
        y = 210+i*61
        text(draw, (44,y), f'Life {i+1}', 21, DIM)
        end = x + round(width*v/reference)
        draw.rectangle((x,y+2,end,y+22),fill=TEAL)
        text(draw, (end+12,y), f'${v:,}', 23, bold=True)
    folder = root/'games/asteroid_capitalist'
    insert(canvas, (780,181,450,289), folder/'last-result.jpg')
    text(draw, (780,478), 'Original end card from the fourth life', 19, DIM)
    text(draw, (44,568), f'${max(balances):,} on the best life', 34, TEAL, True)
    text(draw, (44,622), f'${sum(balances):,} across all five', 32, bold=True)
    text(draw, (780,581), f'{max(balances)/reference:.0%} of the reference on one life.', 23)
    text(draw, (780,624), 'The five-life total clears it.', 23)
    return canvas


def maze_photos(root, episode):
    turns = list(map(json.loads, (root/'turns.jsonl').read_text().splitlines()))
    paths = {p.stem:p for p in (root/'terrain-pictures').glob('*.jpg')}
    for attempt in episode['maze_attempts']:
        for key in ('opening', 'peak', 'depletion'):
            pic = attempt[key]
            if pic:
                paths[pic['sha256']] = root/pic['image']
    candidates = [(row, paths[row['image_sha256']]) for row in turns
                  if row['image_sha256'] in paths and row.get('hud')]
    first = episode['maze_attempts'][0]
    picks = [(1,*min(candidates, key=lambda v: abs(v[0]['seconds']-target)))
             for target in (first['opening']['seconds'], 20, 40)]
    by_frame = {r['frame']:r for r in turns}
    for attempt in episode['maze_attempts']:
        picture = attempt['depletion']
        if picture:
            picks.append((attempt['ordinal'], by_frame[picture['frame']], root/picture['image']))
    last = read_json(root/'last-hud.json')
    picks.append((episode['maze_attempts'][-1]['ordinal'], by_frame[last['frame']], root/'last-hud.jpg'))
    for _,row,path in picks:
        assert sha256(path.read_bytes()).hexdigest()==row['image_sha256']
    return picks


def maze_frame(t, pictures, score):
    canvas, draw = layout('Eight attempts ran out of charge on floor seven.',
                          'September 14 maze  ·  Original pictures from ten minutes of play, shown in game-clock order.')
    attempt,row,path = pictures[min(len(pictures)-1,int(t / 8.7 * len(pictures)))]
    insert(canvas, (44,156,822,499), path)
    text(draw,(890,174), f'Attempt {attempt}  ·  Game clock', 19, DIM)
    text(draw,(890,205), clock(row['seconds']), 43, bold=True)
    text(draw,(890,286), 'Score on this picture', 19, DIM)
    text(draw,(890,317), f"{row['hud']['score']:,}", 48, TEAL, True)
    text(draw,(890,391), f"Floor {row['hud']['floor']}   ·   Charge {row['hud']['battery']}", 22, GOLD)
    text(draw,(890,459), 'Best in ten minutes', 19, DIM)
    text(draw,(890,491), f"{score['comparisons']['observed']['value']:,} pts", 42, bold=True)
    text(draw,(890,567), f"Public reference  {score['rule']['reference']:,}", 22, DIM)
    text(draw,(44,673), 'The ninth attempt was on floor six when the game clock ran out.', 18, DIM)
    return canvas


def render(output):
    with TemporaryDirectory() as temp:
        roots = {}
        for name in ('archive','september-maze','september-circuit'):
            root = Path(temp)/name
            with tarfile.open(ARCHIVES[name]) as archive:
                archive.extractall(root, filter='data')
            roots[name] = root
        scores = {r['game']:r for r in read_json(HERE/'september-circuit.json')['games']}
        historic = read_json(roots['archive']/'practice.json')
        flight = next(e for e in historic['episodes'] if e['game']=='asteroid_capitalist')
        reference = read_json(HERE/'organizer.json')['scoring']['asteroid_capitalist']['reference']
        maze = read_json(roots['september-maze']/'practice.json')
        maze_score = read_json(HERE/'september-maze.json')
        pictures = maze_photos(roots['september-maze'], maze)
        fps = 10
        args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                '-s','1280x720','-r',str(fps),'-i','-','-an','-c:v','libx264','-crf','19',
                '-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(output)]
        with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
            flight_image = flight_frame(roots['archive'], flight, reference)
            for frame in range(255):
                t = frame/fps
                if t < 8:
                    canvas = circuit_frame(t, roots['september-circuit'], scores)
                elif t < 16:
                    canvas = flight_image
                else:
                    canvas = maze_frame(t-16, pictures, maze_score)
                encoder.stdin.write(canvas.tobytes())
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    render(Path(sys.argv[1]))

"""Render the demonstration from the original Mac receipts and camera JPEGs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2]/'site/fonts'
BG, TEXT, MUTED = '#10232b', '#f5f0de', '#b8c9c9'
MINT, ORANGE = '#80dfb5', '#ffba75'
RATE = 15


def face(size, bold=False):
    return ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)


def label(draw, xy, text, size, color=TEXT, bold=False):
    draw.text(xy, text, font=face(size,bold), fill=color, anchor='lt')


def photo(canvas, data, area):
    with Image.open(data) as original:
        pic = ImageOps.contain(original.convert('RGB'), (area[2]-area[0], area[3]-area[1]))
    xy = (area[0]+(area[2]-area[0]-pic.width)//2, area[1]+(area[3]-area[1]-pic.height)//2)
    canvas.paste(pic, xy)
    return xy, pic.size


def describe(action):
    if action['tool'] == 'press_key':
        return action['params']['key'].replace('Arrow','Move ').capitalize()
    if action['tool'] == 'click':
        return 'Click (%s, %s)' % (action['params']['x'], action['params']['y'])
    return 'Wait' if action['tool'] == 'skip' else action['tool']


def show_turn(canvas, draw, path, row, board):
    label(draw,(54,42),'Where do two players first disagree?' if board else 'Two players see the same live game.',43,bold=True)
    label(draw,(55,108),'Four-in-a-row  /  first decision' if board else 'Blarglike maze  /  original game camera',25,MUTED)
    area = (45,170,850,679)
    draw.rounded_rectangle(area, radius=8, fill='#0a171d')
    xy, size = photo(canvas,path,(53,178,842,671))
    if board and row['driver']['tool'] == 'click':
        with Image.open(path) as src:
            x = xy[0]+row['driver']['params']['x']*size[0]/src.width
            y = xy[1]+row['driver']['params']['y']*size[1]/src.height
        draw.ellipse((x-13,y-13,x+13,y+13),outline=ORANGE,width=4)
    for y,title,key in [(214,'Driving player','driver'),(390,'Second player','comparison')]:
        label(draw,(887,y),title,24,MUTED)
        label(draw,(885,y+45),describe(row[key]),34,ORANGE if board else MINT,True)
    label(draw,(887,565),f"Game time  {row['frame']/20:.1f} s",25)
    label(draw,(887,611),'Only the driver plays.' if board else 'Both answers recorded.',22,MUTED)


def result(draw, data):
    label(draw,(64,62),'Checking two players on the maze',48,bold=True)
    label(draw,(66,146),'Elapsed time on the Mac, from launch to exit',28,MUTED)
    times=data['elapsed_seconds']; separate=times['selected']+times['parent']; paired=times['paired']
    for y,name,value,color in [(250,'Separate games',separate,ORANGE),(382,'One shared game',paired,MINT)]:
        label(draw,(67,y),name,32)
        label(draw,(985,y),f'{value:.1f} s',36,color,True)
        draw.rounded_rectangle((68,y+52,68+round(940*value/separate),y+83),radius=8,fill=color)
    label(draw,(65,560),f"{data['matched_prefix']} of {data['turns'][0]} moves matched.",41,bold=True)
    label(draw,(67,632),'30 seconds of game time in each run.',25,MUTED)


def render(root, destination):
    maze=root/'mac-maze-paired'
    board=root/'mac-board-paired/comparison'
    maze_rows=[json.loads(x) for x in (maze/'comparison/turns.jsonl').read_bytes().splitlines()]
    different=json.loads((board/'comparison.json').read_bytes())['first_stop']
    assert different['reason'] == 'different_action'
    frame_image=board/'difference.jpg'
    assert sha256(frame_image.read_bytes()).hexdigest()==different['image_sha256']
    stats=json.loads((root/'mac-maze-comparison.json').read_bytes())
    assert stats['qualified']
    destination.parent.mkdir(parents=True,exist_ok=True)
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(RATE),
          '-i','-','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(destination)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for i in range(16*RATE):
            canvas=Image.new('RGB',(1280,720),BG); draw=ImageDraw.Draw(canvas)
            if i<6*RATE:
                row=maze_rows[15+i//3]
                path=maze/'opening'/("%05d.jpg" % row['frame'])
                assert sha256(path.read_bytes()).hexdigest()==row['image_sha256']
                show_turn(canvas,draw,path,row,False)
            elif i<11*RATE:
                show_turn(canvas,draw,frame_image,different,True)
            else:
                result(draw,stats)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    render(Path(sys.argv[1]),Path(sys.argv[2]))

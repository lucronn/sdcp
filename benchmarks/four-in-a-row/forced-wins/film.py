"""Draw the two independently solved positions and show the original live game cameras."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[2]/'site/fonts'
PAPER,INK,SUBTLE='#f8f6ef','#152521','#385148'
RED,GOLD='#b6323c','#efb844'
RATE=12


def read(path):
    return json.loads(path.read_bytes())


def label(d,x,y,text,size=26,color=INK,bold=False):
    font=ImageFont.truetype(str(FONTS/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)
    d.text((x,y),text,font=font,fill=color,anchor='lt')


def draw_board(d,x,y,position,variation,moves):
    board=[list(col) for col in position]
    recent=None
    for turn,col in enumerate(variation[:moves]):
        recent=col,len(board[col])
        board[col].append('XO'[turn%2])
    step=60
    d.rounded_rectangle((x-6,y-5,x+7*step+6,y+6*step+5),15,fill='#25483e')
    for c,col in enumerate(board):
        for row in range(6):
            center=(x+c*step+30,y+(5-row)*step+30)
            px,py=center
            side=col[row] if row<len(col) else '.'
            color={'X':RED,'O':GOLD,'.':'#f4efdf'}[side]
            d.ellipse((px-22,py-22,px+22,py+22),fill=color)
            if recent==(c,row):
                d.ellipse((px-15,py-15,px+15,py+15),outline='white',width=3)
    if moves==len(variation):
        for c,col in enumerate(board):
            for row,side in enumerate(col):
                for dc,dr in ((0,1),(1,0),(1,1),(1,-1)):
                    if all(0<=c+j*dc<7 and 0<=row+j*dr<len(board[c+j*dc]) and
                           board[c+j*dc][row+j*dr]==side for j in range(1,4)):
                        d.line((x+c*step+30,y+(5-row)*step+30,x+(c+3*dc)*step+30,
                                y+(5-row-3*dr)*step+30),fill='white',width=6)


def illustrative(canvas,example,seconds):
    d=ImageDraw.Draw(canvas)
    title='One move keeps a forced win.' if example['index']==24 else 'Only one column saves the draw.'
    label(d,58,34,title,45,bold=True)
    label(d,60,101,'Generated endgame. Red to move. After its first drop, both sides play optimally.',26,SUBTLE)
    for index,(key,name) in enumerate([('released','Previous player'),('trial','Revised player')]):
        x=88+index*623
        branch=example['branches'][key]
        columns=branch['columns']
        count=min(len(columns), max(1, int((seconds-1.4)/3.5*len(columns))+1))
        label(d,x,170,name,32,bold=True)
        label(d,x,222,f'First drop in column {columns[0]+1}',26,SUBTLE)
        draw_board(d,x,270,example['board'],columns,count)
        if count==len(columns):
            outcome={-1:'Loss',0:'Draw',1:'Win'}[branch['outcome']]
            label(d,x,650,outcome,35,bold=True)


def terminal_picture(root,course):
    folder=root/(course+'-trial')
    data=read(folder/'pictures.json')
    summary=read(root/(course+'-trial.json'))
    frame=summary['terminal_frame']
    frames={round(20*t):key for item in data for t,key in item['recent']+[[item['seconds'],item['image']]]}
    key=frames[frame]
    path=folder/'pictures'/(key+'.jpg')
    assert sha256(path.read_bytes()).hexdigest()==key
    judge=read(HERE.parent/'judge-cameras.json')[course]
    xs,ys=judge['x'],judge['y']; step=xs[1]-xs[0]
    with Image.open(path) as image:
        return image.convert('RGB').crop((round(xs[0]-step*.52),round(ys[0]-step*.52),
                                         round(xs[-1]+step*.52),round(ys[-1]+step*.52)))


def render(root,dest):
    proofs=read(HERE/'proofs.json')['examples']
    primary=read(HERE/'tactics.json')
    extra=read(HERE/'extra.json')
    counts={p:primary[p]['optimal']+sum(g[p] for g in extra) for p in ('released','trial')}
    num_cases=primary['count']+sum(g['count'] for g in extra)
    games=read(HERE/'live.json')
    terminal=[terminal_picture(root,c) for c in ('development','transfer')]
    dest.parent.mkdir(parents=True,exist_ok=True)
    command=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(RATE),
             '-i','-','-an','-c:v','libx264','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as enc:
        for n in range(19*RATE):
            canvas=Image.new('RGB',(1280,720),PAPER)
            t=n/RATE
            if t<13:
                scene=int(t>=6.5)
                illustrative(canvas,proofs[scene],t-6.5*scene)
            else:
                d=ImageDraw.Draw(canvas)
                label(d,58,32,f"Best available result on {counts['trial']} of {num_cases} boards",46,bold=True)
                label(d,60,99,f"The previous player found one on {counts['released']}. The two live games finished the same.",27,SUBTLE)
                for i,(course,title) in enumerate([('development','First computer'),('transfer','Second computer')]):
                    x=86+620*i
                    label(d,x,175,title,28,bold=True)
                    pic=ImageOps.contain(terminal[i],(460,380))
                    canvas.paste(pic,(x,230))
                    r=games[course]['trial']
                    result='Draw' if r['result']=='tie' else 'Win'
                    label(d,x,640,f"{result}  ·  {r['terminal_s']:g} game seconds",29,bold=True)
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait()!=0: raise RuntimeError('Film encoding failed')


if __name__=='__main__':
    render(Path(sys.argv[1]),Path(sys.argv[2]))

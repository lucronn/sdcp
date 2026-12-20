"""Draw the shared October observation and the charge after the two first moves."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from figure import game


def render():
    start = 5376
    selected, _ = game(HERE/'mac/october-selected.tar.xz')
    trial, image = game(HERE/'mac/october-trial.tar.xz', f'fork-{start}.jpg')
    assert sha256(image).hexdigest() == selected[start]['image_sha256'] == trial[start]['image_sha256']
    assert [rows[start]['key'] for rows in (selected,trial)] == ['ArrowUp','ArrowLeft']
    with Image.open(BytesIO(image)) as source:
        width, height = source.size
        cell = min(height/22, width/30)
        left, top = (width-30*cell)/2, (height-20*cell)/2
        bounds = (14, 0, 26, 10)
        crop = source.crop(tuple(round(origin+v*cell) for origin,v in zip((left,top,left,top),bounds)))

    fig, (board, charge) = plt.subplots(1, 2, figsize=(10.6,4.6), gridspec_kw={'width_ratios':[.83,1.3]})
    fig.subplots_adjust(left=.045,right=.98,bottom=.15,top=.78,wspace=.22)
    fig.suptitle('One flower bought seven charge on the next floor',
                 x=.045,y=.965,ha='left',fontsize=19,fontweight='bold')
    board.imshow(crop,extent=(14,26,10,0)); board.set_axis_off()
    board.set_title('Same picture at 4:28.8',loc='left',fontsize=12)
    for label, position, anchor in [
        ('Flower',(19.5,3.5),(15.0,1.8)),
        ('Stairs',(19.5,4.5),(15.0,7.1)),
        ('Player',(20.5,4.5),(22.0,7.7)),
    ]:
        board.annotate(label,position,xytext=anchor,color='white',fontsize=10,
                       bbox=dict(boxstyle='round,pad=.25',fc='#172123',ec='none'),
                       arrowprops=dict(arrowstyle='-',lw=1.1,color='white',shrinkB=5))
    end = next(f for f,r in trial.items() if f>start and (r.get('hud') or {}).get('battery')==0)
    for rows,name,color,style in [(selected,'Stayed for the flower','#087367','-'),
                                   (trial,'Took the stairs','#9c492c','--')]:
        readings=[r for f,r in rows.items() if start<=f<=end and r.get('hud')]
        charge.step([(r['frame']-start)/20 for r in readings],[r['hud']['battery'] for r in readings],
                    where='post',label=name,color=color,ls=style,lw=2)
        entry=next(r for r in readings if r['hud']['floor']==37)
        x=(entry['frame']-start)/20; y=entry['hud']['battery']
        charge.scatter(x,y,color=color,s=42,zorder=4)
        charge.annotate(f'Floor 37 · {y}',(x,y),
                        xytext=(8,11 if style=='-' else -20),textcoords='offset points',
                        color=color,fontsize=10)
    charge.set_title('Charge after the choice',loc='left',fontsize=12)
    charge.set(xlabel='Seconds after the first different move',ylabel='Charge',
               xlim=(-.12,(end-start)/20+.15),ylim=(-.6,23))
    charge.set_yticks([0,5,10,15,20]); charge.spines[['top','right']].set_visible(False)
    charge.grid(axis='y',alpha=.19); charge.legend(loc='upper right',frameon=False,fontsize=9)
    fig.savefig(HERE/'october-flower.png',dpi=150,facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    render()

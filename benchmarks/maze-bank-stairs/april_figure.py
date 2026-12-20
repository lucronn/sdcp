"""Draw the real floor-71 decision and the floors reached in the last forty seconds."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from PIL import Image

from figure import game

HERE = Path(__file__).resolve().parent


def render():
    fast,jpeg=game(HERE/'mac-april.tar.xz','junction-9544.jpg')
    other,_=game(HERE/'mac-april-last-charge.tar.xz')
    assert sha256(jpeg).hexdigest()==fast[9544]['image_sha256']==other[9544]['image_sha256']
    assert (fast[9544]['key'],other[9544]['key'])==('ArrowDown','ArrowUp')
    with Image.open(BytesIO(jpeg)) as image:
        w,h=image.size
        cell=min(h/22,w/30)
        x,y=(w-30*cell)/2,(h-20*cell)/2
        crop=image.crop((round(x+10*cell),round(y+cell),round(x+24*cell),round(y+16*cell))).convert('RGB')
    fig,(arena,finish)=plt.subplots(1,2,figsize=(11.2,4.8),gridspec_kw={'width_ratios':[.8,1.15]})
    fig.subplots_adjust(left=.04,right=.975,top=.81,bottom=.17,wspace=.16)
    fig.suptitle('Floor 86 with one second left',x=.04,y=.97,ha='left',fontsize=21,fontweight='bold')
    arena.imshow(crop,extent=(10,24,16,1));arena.axis('off')
    for name,spot,label in [('Player',(15.5,4.5),(10.3,3.7)),('Stairs',(15.5,5.5),(17.2,7.1)),
                            ('Battery',(21.5,13.5),(15.0,14.2))]:
        arena.annotate(name,spot,xytext=label,fontsize=10,color='white',
                       bbox=dict(boxstyle='round,pad=.22',fc='#161b20',ec='none',alpha=.92),
                       arrowprops=dict(arrowstyle='-',color='white',lw=.95,shrinkB=5))
    arena.set_title('Floor 71 at 7:57',loc='left',fontsize=12)
    for rows,label,color,style in [(fast,'Took stairs','#087367','-'),(other,'Stayed on floor 71','#a14d32','--')]:
        late=[r for r in rows.values() if 560<=r['seconds'] and r.get('hud') and r['hud']['score']==r['hud']['floor']*r['hud']['nutrients']]
        peak=max((r['hud']['score'] for r in late))
        finish.step([r['seconds'] for r in late],[r['hud']['floor'] for r in late],where='post',linestyle=style,
                    color=color,lw=2.3,label=f'{label} · {peak:,} points')
    first=next(r for r in fast.values() if (r.get('hud') or {}).get('floor')==86)
    assert first['seconds']==599.0
    finish.scatter(first['seconds'],86,s=43,color='#087367',zorder=4)
    finish.annotate('9:59',(599,86),xytext=(-3,10),textcoords='offset points',ha='right',fontsize=10)
    finish.set_title('Last 40 game seconds',loc='left',fontsize=12)
    finish.set(xlabel='Game time',ylabel='Floor',xlim=(559.8,600.5),ylim=(80.7,86.7))
    finish.set_xticks([560,570,580,590,600]);finish.xaxis.set_major_formatter(FuncFormatter(lambda s,_:f'{int(s)//60}:{int(s)%60:02}'))
    finish.set_yticks(range(81,87));finish.spines[['top','right']].set_visible(False);finish.grid(axis='y',alpha=.2)
    finish.legend(loc='lower right',frameon=True,framealpha=1,edgecolor='white',fontsize=9)
    fig.savefig(HERE/'april-stairs.png',dpi=150,facecolor='white');plt.close(fig)


if __name__=='__main__':
    render()

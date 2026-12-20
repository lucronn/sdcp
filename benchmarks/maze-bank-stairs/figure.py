"""Draw the shared July picture and the measured charge through depletion."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'maze-flower-on-battery-route/current-notebook/route-only/mac/2026-07-23-trial.tar.xz'


def game(archive, picture=None):
    with tarfile.open(archive, 'r|xz') as stream:
        data = {m.name:stream.extractfile(m).read() for m in stream if m.name in ('turns.jsonl',picture)}
    turns = {r['frame']:r for r in map(json.loads,data['turns.jsonl'].splitlines())}
    return turns, data.get(picture)


def render():
    old, _ = game(OLD)
    new, jpeg = game(HERE/'july.tar.xz', 'junction-8064.jpg')
    start = 8064
    assert sha256(jpeg).hexdigest() == old[start]['image_sha256'] == new[start]['image_sha256']
    assert (old[start]['key'], new[start]['key']) == ('ArrowUp','ArrowLeft')
    frames = list(range(start,8121,8))
    charges = [new[f]['hud']['battery'] for f in frames]
    assert charges == [old[f]['hud']['battery'] for f in frames]
    assert charges[-1] == 0 and new[frames[-1]]['hud']['score'] == old[frames[-1]]['hud']['score'] == 4266
    with Image.open(BytesIO(jpeg)) as raw:
        pic = raw.convert('RGB')
    w,h = pic.size
    cell = min(h/22,w/30)
    left,top = (w-30*cell)/2,(h-20*cell)/2
    bounds=(0,3,14,14)
    crop=pic.crop((round(left+bounds[0]*cell),round(top+bounds[1]*cell),
                   round(left+bounds[2]*cell),round(top+bounds[3]*cell)))
    fig,(arena,charge)=plt.subplots(1,2,figsize=(10.8,4.6),gridspec_kw={'width_ratios':[1,1.05]})
    fig.subplots_adjust(left=.045,right=.965,top=.81,bottom=.18,wspace=.20)
    fig.suptitle('Four more moves on floor 54',x=.045,y=.97,ha='left',fontsize=21,fontweight='bold')
    arena.imshow(crop,extent=(0,14,14,3));arena.axis('off')
    for label,spot,anchor in [('Stairs',(4.5,11.5),(.6,13)),('Player',(5.5,11.5),(8,12.6)),
                              ('Battery',(11.5,5.5),(8,4.5)),('Flower',(2.5,9.5),(.4,7))]:
        arena.annotate(label,spot,xytext=anchor,color='white',fontsize=9,
                       bbox=dict(boxstyle='round,pad=.22',fc='#161b20',ec='none',alpha=.9),
                       arrowprops=dict(arrowstyle='-',color='white',lw=.95,shrinkB=5))
    charge.step([(f-start)/20 for f in frames],charges,where='post',color='#586473',lw=1.7)
    for rows,label,color,shift in [(new,'Took stairs','#087367',(9,8)),(old,'Chased flower','#a14d32',(-85,-27))]:
        first=next(f for f in frames if rows[f]['hud']['floor']==54)
        x,y=(first-start)/20,rows[first]['hud']['battery']
        charge.scatter(x,y,s=65,color=color,zorder=3)
        charge.annotate(f'{label}\nEntered with {y}',(x,y),xytext=shift,textcoords='offset points',
                        color=color,fontsize=10,fontweight='bold')
    charge.scatter(2.8,0,color='#25323b',s=35,zorder=3)
    charge.annotate('Both depleted',(2.8,0),xytext=(-4,25),textcoords='offset points',ha='right',fontsize=9,
                    bbox=dict(fc='white',ec='none',pad=1))
    charge.set(xlabel='Game seconds since the choice',ylabel='Remaining charge',xlim=(-.12,3),ylim=(-.45,8.6))
    charge.set_xticks([0,.4,1,2,2.8]);charge.set_yticks([0,2,4,6,8])
    charge.spines[['top','right']].set_visible(False);charge.grid(axis='y',alpha=.2)
    fig.savefig(HERE/'july-stairs.png',dpi=150,facecolor='white');plt.close(fig)


if __name__=='__main__':
    render()

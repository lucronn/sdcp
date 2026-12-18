"""Draw the affected region from three original, content-addressed practice JPEGs."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

HERE=Path(__file__).resolve().parent
source=HERE.parent
def turns(path):
    return {r['frame']:r for r in json.loads(gzip.decompress(path.read_bytes()))['turns']}

old=turns(source/'exit-oracle.json.gz')
new=turns(HERE/'oracle.json.gz')
tile=427
x,y=tile%30,tile//30
fig,axes=plt.subplots(1,3,figsize=(9.6,2.60))
for axis,(frame,title) in zip(axes,[(1628,'Before the message'),(1672,'2.0 seconds into the message'),(1684,'After one step')],strict=True):
    key=new[frame]['image_sha256']
    assert key==old[frame]['image_sha256']
    path=source/'pictures'/(key+'.jpg')
    if not path.is_file():path=source.parent/'maze-adjacent-batteries/pictures'/(key+'.jpg')
    assert sha256(path.read_bytes()).hexdigest()==key
    with Image.open(path) as image:
        w,h=image.size
        side=min(w/30,h/22)
        px,py=(w-side*30)/2+x*side,(h-side*20)/2+y*side
        bounds=(round(px-2.1*side),round(py-.65*side),round(px+3.8*side),round(py+1.65*side))
        axis.imshow(image.crop(bounds),interpolation='nearest')
        axis.add_patch(Rectangle((px-bounds[0],py-bounds[1]),side,side,fill=False,lw=1.1,edgecolor='#f6c957'))
    value={'.':'floor','#':'wall'}
    first,second=old[frame]['maze_tiles'][tile],new[frame]['maze_tiles'][tile]
    axis.set_title(title,loc='left',fontsize=11)
    axis.set_xlabel(f'First reader    {value[first]}\nRevised reader    {value[second]}',fontsize=10,linespacing=1.5)
    axis.set_xticks([]);axis.set_yticks([])
fig.suptitle('One floor tile under the pickup message',x=.022,ha='left',fontsize=16,weight='bold')
fig.subplots_adjust(left=.018,right=.994,bottom=.23,top=.72,wspace=.045)
fig.savefig(HERE/'floor-under-text.png',dpi=155,bbox_inches='tight')
plt.close(fig)

"""Show each distinct printed score in the paired and single-command races."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

from assess import inputs,cards


def sheet(root,dest):
    images={}
    for group,role,folder in inputs(root):
        for card,image in cards(folder):
            key=card['score_crop']
            images.setdefault(key,[image,[]])[1].append((group,role,card['frame']))
    keys=sorted(images)
    sheet=Image.new('RGB',(822,max(1,(len(keys)+1)//2)*60),'#f7f4e8')
    d=ImageDraw.Draw(sheet)
    for index,key in enumerate(keys):
        x=index%2*411;y=index//2*60
        d.text((x+8,y+15),f'{index+1}  {key[:12]}',fill='#192723',font=ImageFont.load_default(size=17))
        sheet.paste(images[key][0],(x+183,y+7));print(index+1,key,images[key][1])
    sheet.save(dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();sheet(a.root.resolve(),a.out.resolve())

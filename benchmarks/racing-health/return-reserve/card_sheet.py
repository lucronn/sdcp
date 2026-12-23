"""Show each distinct printed score in the paired and single-command races."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

from assess import inputs,cards


def sheet(root,dest,switched=False,*,races=None):
    images={}
    if races is None:
        races=list(inputs(root)) if not switched else [(case,'player',root/'t-switches'/case/'t-player')
                                                      for case in ('first-only','after-first')]
    for group,role,folder in races:
        for card,image in cards(folder):
            key=card['score_crop']
            images.setdefault(key,[image,[]])[1].append((group,role,card['frame']))
    if not images:
        sheet=Image.new('RGB',(640,92*len(races)),'#f7f4e8')
        d=ImageDraw.Draw(sheet)
        for i,(group,role,folder) in enumerate(races):
            end=json.loads((folder/'turns.jsonl').read_bytes().splitlines()[-1])
            key=end['image_sha256']
            raw=folder/'pictures'/(key+'.jpg')
            assert sha256(raw.read_bytes()).hexdigest()==key and end['race_screen']=='racing'
            with Image.open(raw) as image:
                crop=image.convert('RGB').crop((64,64,192,128))
            sheet.paste(crop,(16,i*92+12))
            d.text((162,i*92+30),f"{group} · final camera, frame {end['frame']}",fill='#192723',font=ImageFont.load_default(size=18))
        sheet.save(dest)
        return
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
    p.add_argument('--road-t',action='store_true')
    a=p.parse_args();sheet(a.root.resolve(),a.out.resolve(),a.road_t)

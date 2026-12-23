"""Draw the road T camera and all four registered results from their actual recordings."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent


def draw(folder,dest):
    get=lambda name:json.loads((HERE/name).read_bytes())
    first=get('archived.json')['t']['first']
    routes=get('t-routes.json')['first']
    paired=get('results.json')['races']['t']
    extra=get('t-results.json')
    key=first['image']
    jpeg=folder/'pictures'/(key+'.jpg')
    assert sha256(jpeg.read_bytes()).hexdigest()==key
    with Image.open(jpeg) as original:
        board=original.convert('RGB').crop((64,64,576,576))
    ink='#182b25';muted='#485d54';raspberry='#aa2059';teal='#006a70'
    fonts=HERE.parents[2]/'site/fonts'
    def font(size,bold=False):
        return ImageFont.truetype(str(fonts/('dm-sans-bold.ttf' if bold else 'dm-sans.ttf')),size)
    doc=Image.new('RGB',(1440,800),'#f6f3e9');d=ImageDraw.Draw(doc)
    def text(x,y,value,size,bold=False,color=ink):
        d.text((x,y),value,font=font(size,bold),fill=color)
    text(48,31,'One changed turn, four full races',52,True)
    text(50,112,'Road T at 26.20 s. Both drivers saw 147 points and had four frames of steering already queued.',28,color=muted)
    a=ImageDraw.Draw(board)
    for role,color in (('release',raspberry),('trial',teal)):
        pts=[(2*v['x']+1,2*v['pictured_y']+1) for v in routes[role]['route']]
        for p,q in zip(pts,pts[1:]):
            if 0<=p[1]<512 and 0<=q[1]<512:a.line((p,q),fill=color,width=4)
    doc.paste(board,(48,204))
    text(50,736,'Released plan',25,True,raspberry);text(275,736,'Trial plan',25,True,teal)
    for x,title in ((610,'At 26.20 s'),(824,'Later driver'),(1045,'First life'),(1228,'Best / crashes')):
        text(x,222,title,22,True,muted)
    table=[('Up','Release',paired['release']),('Wait','Release',extra['first-only']['race']),
           ('Up','Trial',extra['after-first']['race']),('Wait','Trial',paired['trial'])]
    for i,(cmd,policy,r) in enumerate(table):
        y=287+86*i
        for x,value in ((610,cmd),(824,policy),(1045,str(r['first_life'])),(1228,f"{r['best']} / {r['crashes']}")):
            text(x,y,value,31,True)
    text(610,676,'Up = one empty frame, then three frames up.',24,color=muted)
    text(610,719,'Each race lasted two minutes.',24,color=muted)
    doc.save(dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('release',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();draw(a.release.resolve(),a.out.resolve())

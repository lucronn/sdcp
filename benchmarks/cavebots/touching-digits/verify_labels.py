"""Re-read the archived counter corpus, full labeled screens, Linux holdout and joined-glyph controls."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image
from decoder import cave_number
from pixels import cave_ink,cave_number as old_number

HERE=Path(__file__).resolve().parent
BANK=HERE/'labels'


def read(path):
    return json.loads(path.read_text())


def normalized(path):
    with Image.open(path) as im:
        assert im.size==(1600,900)
        im.draft('RGB',(480,270))
        return im.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)


def audit():
    with gzip.open(BANK/'fields.json.gz','rt') as stream:
        fields=json.load(stream)
    sources=set()
    changed=Counter()
    with ZipFile(BANK/'masks.zip') as z:
        scores={}
        for run,frame,source,field,old,new,mask in fields:
            if mask not in scores:
                data=z.read(mask)
                assert sha256(data).hexdigest()==mask
                ink=Image.frombytes('L',(80,28),data)
                scores[mask]=(old_number(ink,0),cave_number(ink,0))
            assert scores[mask]==(old,new)
            sources.add(source)
            if old!=new:
                changed[(old,new)]+=1
    metrics=Counter()
    for r in read(BANK/'labels.json'):
        path=BANK/'sources'/(r['source']+'.jpg')
        assert sha256(path.read_bytes()).hexdigest()==r['source']
        with Image.open(path) as full, Image.open(BANK/(r['id']+'-original.png')) as pictured:
            assert full.crop(r['box']).tobytes()==pictured.tobytes()
        x=r['left']
        patch=normalized(path).crop((x,498,x+80,526))
        with Image.open(BANK/(r['id']+'-input.png')) as saved:
            assert patch.tobytes()==saved.tobytes()
        ink=cave_ink(patch)
        assert sha256(ink.tobytes()).hexdigest()==r['mask'] and scores[r['mask']]==(r['old'],r['new'])
        metrics['labeled']+=1
        for which in ('old','new'):
            value=r[which]
            kind='correct' if value==r['printed'] else 'unknown' if value is None else 'wrong'
            metrics[which+'_'+kind]+=1
    holdout=HERE.parent/'reconciliation'/'digit-check'
    linux=[]
    for r in read(holdout/'labels.json'):
        with Image.open(holdout/f"{r['id']:03}-read.png") as im:ink=cave_ink(im)
        a,b=old_number(ink,0),cave_number(ink,0)
        assert a==b==r['corrected']
        linux.append(b==r['label'])
    atlas={}
    for value,num in ((0,'003'),(1,'005'),(5,'008'),(7,'010'),(9,'009')):
        with Image.open(BANK/(num+'-input.png')) as source:
            patch=cave_ink(source)
        l,r=re.search(b'\\x01+',bytes(patch.getprojection()[0])).span()
        atlas[value]=patch.crop((l,0,r,28))
    stress=Counter()
    for i,a in atlas.items():
        for j,b in atlas.items():
            joined=Image.new('L',(80,28))
            joined.paste(a,(6,0))
            joined.paste(b,(6+a.width,0))
            got=cave_number(joined,0)
            if a.width+b.width<18:
                assert (i,j,got)==(1,1,0)
                stress['outside_width']+=1
            elif got is None:
                stress['unknown']+=1
            else:
                assert got==10*i+j
                stress['correct']+=1
    return dict(screens=len(sources),fields=len(fields),masks=len(scores),
                changed=[dict(old=a,new=b,fields=count) for (a,b),count in changed.items()],
                labels=dict(metrics),linux_existing=dict(labels=len(linux),correct=sum(linux)),
                constructed_pairs=dict(stress))


if __name__=='__main__':
    result=audit()
    assert result==read(BANK/'summary.json')
    print(json.dumps(result,indent=2))

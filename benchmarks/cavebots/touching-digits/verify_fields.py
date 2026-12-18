"""Check the old and revised reads for every battle observation in the four new games."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from zipfile import ZipFile
from PIL import Image

from verify import HERE, PARENTS, normalized, read, rows
from decoder import cave_number
from pixels import cave_ink, cave_number as old_number


def audit(name):
    folder=HERE/name
    battle={r['frame']:r['hash'] for r in rows(folder) if r['scene']=='battle'}
    with gzip.open(folder/'field-frames.json.gz','rt') as f:
        ledger=json.load(f)
    assert [r[0] for r in ledger]==list(battle)
    examples={(r['field'],r['index']):r for r in read(folder/'field-changes.json')}
    counts=Counter()
    with ZipFile(folder/'field-masks.zip') as patches:
        scores={}
        for member in patches.namelist():
            mask=Image.frombytes('L',(80,28),patches.read(member))
            scores[int(member)]=(old_number(mask,0),cave_number(mask,0))
        for frame,*values in ledger:
            assert len(values)==3
            for field,idx,left in zip(('energy','iron','stone'),values,(123,416,749)):
                old,new=scores[idx]
                if old==new:
                    continue
                key=field,idx
                ex=examples[key]
                if key not in counts:
                    assert (ex['frame'],ex['hash'],ex['old'],ex['new'])==(frame,battle[frame],old,new)
                    path=HERE/'pictures'/(battle[frame]+'.jpg')
                    assert sha256(path.read_bytes()).hexdigest()==battle[frame]
                    boxes={'energy':(8,819,290,883),'iron':(550,819,868,883),'stone':(1080,819,1385,883)}
                    with Image.open(path) as original, Image.open(folder/ex['crop']) as saved:
                        crop=original.crop(boxes[field])
                        assert crop.resize((crop.width*2,crop.height*2)).tobytes()==saved.tobytes()
                    ink=cave_ink(normalized(path).crop((left,498,left+80,526)))
                    assert ink.tobytes()==patches.read(str(idx))
                counts[key]+=1
    assert dict(counts)=={key:r['count'] for key,r in examples.items()}
    return dict(battle_frames=len(ledger),fields=3*len(ledger),changed=sum(counts.values()),examples=len(examples))


if __name__=='__main__':
    computed={name:audit(name) for name in PARENTS}
    assert computed==read(HERE/'field-summary.json')
    print(json.dumps(computed,indent=2))

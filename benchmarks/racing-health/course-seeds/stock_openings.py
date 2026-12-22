"""Recover earlier stock layout evidence from its archived camera and receipts."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

from measure import orange_boxes, read


def check(root):
    evidence={}
    for name in ('july-release','july-trial','september-release','september-trial'):
        path=root/name
        receipt=read(path/'practice.json')
        photos={}
        for sample in receipt['racing_opening']['samples']:
            frame=sample['frame']
            picture=path/'opening'/f'{frame:05d}.jpg'
            assert sha256(picture.read_bytes()).hexdigest()==sample['image_sha256']
            photos[str(frame)]=dict(image=sample['image_sha256'],boxes=orange_boxes(picture))
        evidence[name]=dict(seed=receipt['seed'],layout=receipt['racing_opening']['layout_sha256'],photos=photos)
    assert len({x['seed'] for x in evidence.values()})==2 and len({x['layout'] for x in evidence.values()})==1
    geometry=[{t:p['boxes'] for t,p in x['photos'].items()} for x in evidence.values()]
    assert all(g==geometry[0] for g in geometry) and sum(map(len,geometry[0].values()))>=5
    return evidence


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    p.add_argument('stock',type=Path)
    print(json.dumps(check(p.parse_args().stock),indent=2))

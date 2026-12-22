"""Check the later opening photographs and controls through both versions of practice."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from capture import UPDATED
from measure import components, inspect, read


def opening(root, record):
    from agent import track_image, race_colors

    turns = {t['frame']:t for t in map(json.loads,(root/'turns.jsonl').read_bytes().splitlines())}
    boxes=[]
    for s in record['samples']:
        f=s['frame']
        jpeg=(root/'opening'/f'{f:05d}.jpg').read_bytes()
        assert sha256(jpeg).hexdigest()==s['image_sha256']==turns[f]['image_sha256']
        mask = np.asarray(race_colors(track_image(jpeg)).hazards)[24:144]
        observed=sorted([l,t+24,r,b+24] for l,t,r,b,_ in components(mask,diagonal=True)
                        if 0<l and r<256 and 0<t and b<120 and 4<=r-l<=28 and 4<=b-t<=28)
        assert observed==s['obstacles']
        boxes.append(observed)
    assert sha256(json.dumps(boxes,separators=(',',':')).encode()).hexdigest()==record['layout_sha256']
    return [len(b) for b in boxes]


def compare(first, final):
    from practice_notebook import pictured_racing_opening

    assert read(final/'identity.json')['package']==UPDATED
    summary={}
    for name, seed in [('stock',None),('layout-a',314159),('layout-b',271828),('repeat-a',314159)]:
        path=first/name
        row, _, previous=inspect(path,seed)
        current=pictured_racing_opening(path,previous)
        counts=opening(path,current)
        summary[name]=dict(layout=current['layout_sha256'],obstacle_counts=counts, original_reported=row['opening_layout'])
        if name in ('layout-a','layout-b'):
            fresh, _, turns=inspect(final/name,seed)
            assert read(final/name/'practice.json')['racing_opening']==current
            assert opening(final/name,current)==counts
            same=sum((a['frame'],a['tool'],a['params'],a['image_sha256'])==(b['frame'],b['tool'],b['params'],b['image_sha256'])
                     for a,b in zip(previous,turns))
            summary[name].update(matched_turns_and_photos=same,score=fresh['score'],complete=fresh['complete'])
            assert same==len(previous)==len(turns)==149 and fresh['complete'] and fresh['score']==row['score']
    assert summary['layout-a']['layout']==summary['repeat-a']['layout']
    assert len({v['layout'] for v in summary.values()})==3
    assert summary['stock']['original_reported']==summary['stock']['layout']
    return summary


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for name in ('original','repeat','source'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.source.resolve()))
    print(json.dumps(compare(a.original,a.repeat),indent=2))

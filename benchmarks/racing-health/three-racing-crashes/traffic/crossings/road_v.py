"""Locate the first camera and score changes between two live Road V entrants."""
import argparse
import sys
from pathlib import Path

from courses import HEALTH, HERE
from pair import read, save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import parsed, steering


def compare(root):
    paths=[root/('v-'+role) for role in ('release','trial')]
    ids=read(HERE/'builds.json')
    for role,path in zip(('release','trial'),paths,strict=True):
        assert read(path/'practice.json')['notebook_sha256']==ids[role]['notebook']
        assert read(path/'practice.json')['practice_racing_layout']['seed']==827579
    turns=[{row['frame']:row for row in parsed(path,'turns.jsonl')} for path in paths]
    compared=steering(*paths)
    first=compared['first_different_request']
    choices=[dict(tool=t[first]['tool'],params=t[first]['params']) for t in turns] if first is not None else []
    return dict(camera=compared,choices=choices,
                finish=[dict(score=read(p/'practice.json')['racing']['best_visible'],
                             crashes=len(read(p/'practice.json')['racing']['completed_scores'])) for p in paths])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    facts=compare(a.root.resolve())
    if a.check:
        assert facts==read(HERE/'v-camera.json')
    else:
        save(HERE/'v-camera.json',facts)
    print(facts)

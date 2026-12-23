"""Identify the first changed opening reply and the last tied score in the parent recordings."""
import argparse
from pathlib import Path
import sys
from switch import HERE, HEALTH, PARENTS, ROADS, ROLES, read, save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import parsed, steering


def cutoffs(originals):
    result={}
    prior=read(PARENTS/'primary.json')
    for road,seed in ROADS.items():
        parent=originals/road
        races={r:parent/(road+'-'+r) for r in ROLES}
        assert all(prior['roads'][road][r]['complete'] for r in ROLES)
        path=steering(races['release'],races['trial'])
        assert path==prior['comparisons'][road]
        turns={r:{t['frame']:t for t in parsed(folder,'turns.jsonl')} for r,folder in races.items()}
        if road=='open6':
            cutoff=path['first_different_request']
        else:
            cutoff=max(f for f,t in turns['release'].items() if t['race_screen']=='racing'
                       and turns['trial'][f]['race_screen']=='racing' and type(t['race_score'])==int
                       and t['race_score']==turns['trial'][f]['race_score'])
        result[road]=dict(frame=cutoff,seed=seed,parents={r:dict(score=turns[r][cutoff]['race_score'],
                picture=turns[r][cutoff]['image_sha256']) for r in ROLES})
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('originals',type=Path)
    p.add_argument('--check',action='store_true');a=p.parse_args()
    measured=cutoffs(a.originals.resolve())
    if a.check:assert measured==read(HERE/'cutoffs.json')
    else:save(HERE/'cutoffs.json',measured)

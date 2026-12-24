"""Check the earlier search on the original 240 boards and the registered fresh 48."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from referee import sample
from grade import grade
from extra_boards import SEEDS
from continuations import validate


def compare(old,new):
    pins=json.loads((HERE/'players.json').read_bytes())
    past=set()
    groups=[]
    for seed in (2026122404,*SEEDS,2026122417):
        fresh=seed==2026122417
        cases=sample(seed,holes_counts=(12,14),per_group=24) if fresh else sample(seed)
        for case in cases['cases']:
            key=tuple(case['board'])
            assert key not in past
            past.add(key)
        report=grade(cases,old,new,pins)
        second=validate(cases,report)
        assert second['verified_positions']==48
        groups.append(dict(seed=seed,fresh=fresh,count=48,released=report['released'],trial=report['trial'],
                           improved=report['improved'],worse=report['worse'],changed=second['examples']))
    return groups


if __name__=='__main__':
    old,new,out=map(Path,sys.argv[1:]);groups=compare(old,new)
    out.write_text(json.dumps(groups,indent=2)+'\n')
    print([(g['seed'],g['released']['optimal'],g['trial']['optimal'],g['worse']) for g in groups])

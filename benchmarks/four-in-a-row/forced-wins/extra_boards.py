"""Out-of-sample check for the same frozen strategies and initial sampling distribution."""
from pathlib import Path
import json
import sys

from referee import sample
from grade import grade

SEEDS=(8841,8842,8843,8844)

if __name__=='__main__':
    old,new,out=map(Path,sys.argv[1:])
    groups=[]
    seen=set()
    original=json.loads(Path(__file__).with_name('positions.json').read_bytes())
    seen.update(tuple(r['board']) for r in original['cases'])
    for seed in SEEDS:
        cases=sample(seed)
        for case in cases['cases']:
            key=tuple(case['board'])
            assert key not in seen
            seen.add(key)
        report=grade(cases,old,new)
        groups.append(dict(seed=seed,count=report['count'],released=report['released']['optimal'],
                           trial=report['trial']['optimal'],worse=report['worse'],
                           changes=[dict(index=i,board=cases['cases'][i]['board'],choices=report['rows'][i])
                                    for i in report['improved']+report['worse']]))
    out.write_text(json.dumps(groups,indent=2)+'\n')
    print([(r['seed'],r['released'],r['trial']) for r in groups])

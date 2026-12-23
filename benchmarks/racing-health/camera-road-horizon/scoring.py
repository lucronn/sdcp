"""Read the photographed scores and apply the pre-registered road criteria."""
import argparse
from pathlib import Path
from courses import COURSES, HEALTH, HERE, PRIMARY, REMAINING
from pair import read, save
from race_scorecards import audited_roads

GROUPS = {'familiar': PRIMARY, 'unseen': REMAINING}
PRIOR = HEALTH/'three-racing-crashes/traffic/crossings'


def totals(roads):
    return {role:{key:sum(pair[role][key] for pair in roads.values()) for key in ('best','crashes','missing','controls')}
            for role in ('release','trial')}


def compare(root, group, repeat_root=None):
    names=GROUPS[group]
    rows=audited_roads(root,read(HERE/(group+'-labels.json')),HERE,{n:COURSES[n] for n in names})
    if repeat_root is not None:
        allowed=read(HERE/'repeat-registration.json')[group]
        incomplete={n for n,pair in rows.items() if not all(r['complete'] for r in pair.values())}
        assert set(allowed)==incomplete
        repeated=audited_roads(repeat_root,read(HERE/(group+'-repeat-labels.json')),HERE,{n:COURSES[n] for n in allowed})
        for road,pair in repeated.items():
            assert pair['release']['layout']==rows[road]['release']['layout']
            rows[road]=pair
    known={road:r['release']['layout'] for batch in ('primary','regression')
           for road,r in read(PRIOR/(batch+'.json'))['roads'].items()}
    assert len(known)==22
    layouts=[r['release']['layout'] for r in rows.values()]
    assert len(layouts)==len(set(layouts))
    score=totals(rows)
    checks={'clocks':all(r['complete'] for p in rows.values() for r in p.values())}
    if group=='familiar':
        assert set(known)==set(rows) and all(known[n]==r['release']['layout'] for n,r in rows.items())
        checks['rescued_z3']=rows['z3']['trial']['best']>=675 and rows['z3']['trial']['crashes']==0
        for n,pair in rows.items():
            if n!='z3':
                checks[n+'_score']=pair['trial']['best']>=pair['release']['best']
                checks[n+'_crashes']=pair['trial']['crashes']<=pair['release']['crashes']
    else:
        assert set(layouts).isdisjoint(known.values())
        checks.update(score=score['trial']['best']>=score['release']['best'],
                      crashes=score['trial']['crashes']<=score['release']['crashes'],
                      retained_finishes=all(p['release']['crashes'] or not p['trial']['crashes'] for p in rows.values()))
    return dict(roads=rows,totals=score,checks=checks,passed=all(checks.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('group',choices=GROUPS)
    p.add_argument('--repeat-root',type=Path)
    p.add_argument('--first',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    assert not(a.first and a.repeat_root)
    report=compare(a.root.resolve(),a.group,a.repeat_root)
    target=HERE/(('first-' if a.first else '')+a.group+'.json')
    if a.check: assert read(target)==report
    else: save(target,report)
    print(report['checks'])

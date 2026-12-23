"""Apply the registered tests to the full race clocks and pictured scores."""
import argparse
from pathlib import Path
import sys
from courses import COURSES, HEALTH, HERE, PRIMARY, REMAINING
from pair import read,save
from race_scorecards import audited_roads
sys.path.insert(0,str(HEALTH/'return-reserve'))
from card_sheet import sheet


def totals(roads,names):
    return {role:{key:sum(roads[n][role][key] for n in names) for key in ('best','crashes','missing','controls')}
            for role in ('release','trial')}


def compare(root,group,repeat_root=None):
    names=PRIMARY if group=='primary' else REMAINING
    rows=audited_roads(root,read(HERE/(group+'-labels.json')),HERE,{n:COURSES[n] for n in names})
    if repeat_root is not None:
        registered=read(HERE/'repeat-registration.json')[group]
        assert set(registered)=={name for name,pair in rows.items() if not all(r['complete'] for r in pair.values())}
        repeated=audited_roads(repeat_root,read(HERE/(group+'-repeat-labels.json')),HERE,{n:COURSES[n] for n in registered})
        for name,pair in repeated.items():
            assert pair['release']['layout']==rows[name]['release']['layout']
            rows[name]=pair
    old=HEALTH/'road-debris/low-health'
    known={n:r['trial']['layout'] for f in ('primary','qualified-regression') for n,r in read(old/(f+'.json'))['roads'].items()}
    known['a']=read(HEALTH/'visible-lookahead/results.json')['roads']['a']['release']['layout']
    fresh=[r['release']['layout'] for n,r in rows.items() if n.startswith('new')]
    assert all(pair['release']['layout']==read(HERE.parent/'primary.json')['roads'][n]['release']['layout'] for n,pair in rows.items() if n=='new1')
    assert len(set(fresh))==len(fresh) and set(fresh).isdisjoint(known.values())
    assert all(pair['release']['layout']==known[n] for n,pair in rows.items() if n in known)
    checks=dict(clocks=all(r['complete'] for pair in rows.values() for r in pair.values()))
    if group=='primary':
        z=rows['z3']
        checks.update(z3_score=z['trial']['best']>=675,z3_crashes=z['trial']['crashes']==0)
        for name in ('s','t','e','a','new1'):
            road=rows[name]
            checks[name+'_score']=road['trial']['best']>=road['release']['best']
            checks[name+'_crashes']=road['trial']['crashes']<=road['release']['crashes']
    else:
        primary=read(HERE/'primary.json')['roads']
        assert primary['new1']['release']['layout'] not in fresh
        for label,data,seq in [('remaining',rows,[n for n in names if n in known]),('fresh',{**primary,**rows},['new2','new3','new4'])]:
            group_sum=totals(data,seq)
            checks[label+'_score']=group_sum['trial']['best']>=group_sum['release']['best']
            checks[label+'_crashes']=group_sum['trial']['crashes']<=group_sum['release']['crashes']
    return dict(roads=rows,totals=totals(rows,names),checks=checks,passed=all(checks.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('group',choices=('primary','regression'))
    p.add_argument('--cards',action='store_true')
    p.add_argument('--first',action='store_true')
    p.add_argument('--repeat-root',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    root=a.root.resolve()
    names=PRIMARY if a.group=='primary' else REMAINING
    if a.cards:
        sheet(root,HERE/(a.group+'-cards.png'),races=[(n,r,root/n/(n+'-'+r)) for n in names for r in ('release','trial')])
    else:
        assert not (a.first and a.repeat_root)
        report=compare(root,a.group,a.repeat_root)
        path=HERE/(('first-' if a.first else '')+a.group+'.json')
        if a.check:
            assert report==read(path)
        else:
            save(path,report)
        print(report['checks'])

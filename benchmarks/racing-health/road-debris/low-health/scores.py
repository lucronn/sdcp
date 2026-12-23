"""Read every original scorecard and apply the registered primary and regression comparisons."""
import argparse
from pathlib import Path
import sys

from courses import COURSES, HEALTH, HERE, read
from pair import save
from race_scorecards import audited_roads
sys.path.insert(0, str(HEALTH / 'return-reserve'))
from card_sheet import sheet

PRIMARY = ('s','t','f','stock','w','x')
OLDER = ('e','o','p','q','r','u','v','y')
FRESH = ('z1','z2','z3')


def summaries(roads,names):
    return {role:{k:sum(roads[n][role][k] for n in names) for k in ('best','crashes','controls','missing')}
            for role in ('release','trial')}


def group_checks(group):
    trial,release = group['trial'],group['release']
    return trial['best'] >= release['best'],trial['crashes'] <= release['crashes']


def evaluate(root,group,files=None):
    names = PRIMARY if group == 'primary' else OLDER + FRESH
    rows = audited_roads(root,read(HERE/(group+'-labels.json')),HERE,{n:COURSES[n] for n in names},host_files=files)
    known = {}
    for study in ('last-clear-turn','refill-value','return-reserve/committed-return'):
        known.update({n:pair['release']['layout'] for n,pair in read(HEALTH/study/'results.json')['roads'].items()})
    if group == 'regression':
        known['y'] = read(HERE.parent/'results.json')['roads']['y']['release']['layout']
    assert len({rows[n]['release']['layout'] for n in rows}) == len(rows)
    for name,pair in rows.items():
        layout = pair['release']['layout']
        assert (layout not in known.values()) if name in FRESH else (layout == known[name])
    return evaluate_scores(rows,group)


def evaluate_scores(rows,group):
    names = PRIMARY if group == 'primary' else OLDER + FRESH
    checks = {'clocks':all(r['complete'] for p in rows.values() for r in p.values())}
    totals = {'all':summaries(rows,names)}
    if group == 'primary':
        for name in ('s','t'):
            trial,release = rows[name]['trial'],rows[name]['release']
            checks[name+'_crash_free'] = trial['crashes'] == 0
            checks[name+'_score'] = trial['best'] >= release['best'] if name=='s' else trial['best'] > release['best']
        totals['known'] = summaries(rows,('f','stock'))
        totals['wx'] = summaries(rows,('w','x'))
        checks['known_score'],_ = group_checks(totals['known'])
        checks['known_crash_free'] = totals['known']['trial']['crashes'] == 0
        checks['wx_score'],checks['wx_crashes'] = group_checks(totals['wx'])
    else:
        for label,selected in (('older',OLDER),('fresh',FRESH)):
            totals[label]=summaries(rows,selected)
            checks[label+'_points'],checks[label+'_crashes']=group_checks(totals[label])
    return dict(roads=rows,totals=totals,checks=checks,passes=all(checks.values()))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('group',choices=('primary','regression'))
    p.add_argument('--cards',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    root=a.root.resolve()
    if a.cards:
        names=PRIMARY if a.group=='primary' else OLDER+FRESH
        sheet(root,HERE/(a.group+'-cards.png'),races=[(n,r,root/n/(n+'-'+r)) for n in names for r in ('release','trial')])
    else:
        data=evaluate(root,a.group)
        target=HERE/(a.group+'.json')
        if a.check:
            assert read(target)==data
        else:
            save(target,data)
        print(data['checks'],data['passes'])

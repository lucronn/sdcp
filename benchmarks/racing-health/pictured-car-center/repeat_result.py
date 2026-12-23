"""Score the single supplemental F pair without changing the first-attempt selection."""
import argparse
import json
from pathlib import Path
import sys
from study import HERE
from pair import read
from cross_hosts import compare

sys.path.insert(0,str(HERE.parent/'successive-obstacles'))
from cards import cards


def result(race, mac, study=HERE):
    labels=read(study/'repeat-cards.json')
    used=set()
    reports={}
    for role in ('release','trial'):
        row=read(race/(role+'-audit.json'))
        original=race/('f-'+role)
        practice=read(original/'practice.json')
        assert practice['practice_racing_layout']['seed']==223607 and row['seconds']==120
        assert row['matched']==row['turns'] and row['turns']+row['decision_grid']['unobserved_points']==599
        assert row['drawn']==2400 and row['raw'] is None and row['saved']==0
        points=[]
        for (card,_),onset,automatic in zip(cards(original),row['crash_frames'],row['printed_scores'],strict=True):
            assert 0<=card['frame']-onset<4
            key=card['score_crop']
            used.add(key)
            printed=labels[key]
            assert type(printed) is int and printed>=0 and (automatic is None or printed==automatic)
            points.append(printed)
        assert len(points)==row['crashes']
        reports[role]=dict(controls=row['matched'],complete=row['complete'],missing=row['decision_grid']['unobserved_points'],
             crashes=row['crashes'],best=max([row['hud_best'],*points]),final=row['final'],cards=points,layout=row['layout'])
    assert used==set(labels) and reports['release']['layout']==reports['trial']['layout']
    return dict(linux=reports,compared_with_mac=compare(race,mac,builds=read(study/'builds.json')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('race',type=Path)
    p.add_argument('mac',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    report=result(a.race,a.mac)
    if a.check:
        assert read(HERE/'f-repeat.json')==report
    else:
        print(json.dumps(report,indent=2))

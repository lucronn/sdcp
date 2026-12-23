"""Score the retained first attempts and apply the prospective selection criteria."""
import argparse
import json
from pathlib import Path
from study import COURSES, HERE
from pair import read

from race_scorecards import audited_roads


def score(root,labels):
    roads = audited_roads(root, labels, HERE, COURSES)
    def diff(road,field):
        return roads[road]['trial'][field]-roads[road]['release'][field]
    gates=dict(complete=all(row['complete'] for pair in roads.values() for row in pair.values()),
               f_fewer_crashes=diff('f','crashes')<0,f_higher_score=diff('f','best')>0,
               previous=all(diff(n,'crashes')<=0 and diff(n,'best')>=0 for n in ('e','k','l','stock')),
               new_crashes=all(diff(n,'crashes')<=0 for n in ('m','n')),
               combined_new=sum(diff(n,'best') for n in ('m','n'))>=0)
    return dict(roads=roads,controls=sum(r['controls'] for pair in roads.values() for r in pair.values()),
                selection_checks=gates,qualifies_for_stock=all(gates.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=score(a.root,read(HERE/'card-labels.json'))
    path=HERE/'results.json'
    if a.check:
        assert read(path)==result
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
    print(result['selection_checks'])

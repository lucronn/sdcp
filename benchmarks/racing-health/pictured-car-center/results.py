"""Score the retained first attempts and apply the prospective selection criteria."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from study import COURSES, HERE
from pair import read

sys.path.insert(0,str(HERE.parent/'successive-obstacles'))
from cards import cards


def score(root,labels):
    roads={}
    used=set()
    builds=read(HERE/'builds.json')
    for road,(seed,seconds,first) in COURSES.items():
        folder=root/road
        host=read(folder/'host.json')
        assert host['os']=='Linux' and host['machine']=='x86_64' and host['order'][0]==first
        assert host['stage']['verified_files']==102 and host['stage']['notebook']==builds['release']['notebook']
        pair=roads[road]={}
        for role in ('release','trial'):
            row=read(folder/(role+'-audit.json'))
            path=folder/(road+'-'+role)
            receipt=read(path/'practice.json')
            assert row['seconds']==seconds==receipt['game_s'] and row['book']==builds[role]['notebook']
            assert (receipt.get('practice_racing_layout') or {}).get('seed')==seed
            assert row['turns']==row['matched']==row['decision_grid']['observed_points']
            assert row['drawn']==seconds*20 and row['raw'] is None and row['saved']==0
            wanted=seconds*5-1
            missing=row['decision_grid']['unobserved_points']
            assert wanted-row['turns']==missing
            if row['complete']:
                assert row['camera_frames']==wanted*4 and missing==0
            peak=receipt['racing_peak_picture']
            assert sha256((path/peak['image']).read_bytes()).hexdigest()==peak['sha256']
            assert peak['score']==row['hud_best']==receipt['racing']['best_visible']
            pictured=[]
            for (card,_),onset,automatic in zip(cards(path),row['crash_frames'],row['printed_scores'],strict=True):
                assert 0<=card['frame']-onset<4
                crop=card['score_crop']
                value=labels[crop]
                assert type(value) is int and value>=0 and (automatic is None or value==automatic)
                used.add(crop)
                pictured.append(value)
            assert len(pictured)==row['crashes']
            pair[role]=dict(seconds=seconds,best=max([row['hud_best'],*pictured]),crashes=row['crashes'],cards=pictured,
                final=row['final'],crash_frames=row['crash_frames'],complete=row['complete'],controls=row['matched'],
                camera_frames=row['camera_frames'],missing=missing,layout=row['layout'])
        assert pair['trial']['layout']==pair['release']['layout']
    assert used==set(labels)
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

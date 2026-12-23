"""Read every original racing score, count across lives, and apply the registered release rule."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from study import COURSES, HERE
from pair import read
from race_scorecards import audited_roads, cards

ROLES = ('release','trial')


def across_lives(folder, card_points, track_image, read_race_score):
    end = json.loads((folder/'turns.jsonl').read_bytes().splitlines()[-1])
    key = end['image_sha256']
    raw = (folder/'pictures'/(key+'.jpg')).read_bytes()
    assert sha256(raw).hexdigest()==key
    scene,score = read_race_score(track_image(raw))
    assert (scene,score)==(end['race_screen'],end['race_score'])
    if scene=='racing' and score is not None:
        total = sum(card_points)+score
    elif scene=='menu' and card_points and score==card_points[-1]:
        total = sum(card_points)
    else:
        total = None
    return dict(total=total,final_frame=end['frame'],final_scene=scene,final_score=score,final_image=key)


def compare(root, players):
    sys.path[:0] = [str(players/'release'),str(players/'kit')]
    from agent import track_image
    from race_score import read_race_score
    groups=audited_roads(root,read(HERE/'card-labels.json'),HERE,COURSES,host_files={'v':'recovered-host.json'})
    used = {row['release']['layout'] for row in read(HERE.parent/'refill-value/results.json')['roads'].values()}
    layouts = {name:row['release']['layout'] for name,row in groups.items()}
    familiar=('e','f','o','p','stock')
    unseen=('t','u','v')
    assert len(set(layouts.values()))==len(groups)
    assert all(layouts[n] not in used for n in unseen)
    for name,group in groups.items():
        for role,row in group.items():
            row['lives']=across_lives(root/name/(name+'-'+role),row['cards'],track_image,read_race_score)
    totals={}
    for group,names in (('familiar',familiar),('new',unseen),('all',tuple(COURSES))):
        totals[group]={}
        for role in ROLES:
            rows=[groups[name][role] for name in names]
            life_totals=[r['lives']['total'] for r in rows]
            totals[group][role]=dict(**{key:sum(r[key] for r in rows) for key in ('best','crashes','controls','missing')},
                                     across_lives=sum(life_totals) if None not in life_totals else None)
    s=groups['s']
    known,new=totals['familiar'],totals['new']
    checks=dict(clocks=all(r['complete'] for road in groups.values() for r in road.values()),
                s_no_crash=s['trial']['crashes']==0,s_points=s['trial']['best']>=s['release']['best'],
                familiar_no_crash=known['trial']['crashes']==0,
                familiar_points=known['trial']['best']>=known['release']['best'],
                new_crashes=new['trial']['crashes']<=new['release']['crashes'],
                new_points=new['trial']['best']>=new['release']['best'])
    return dict(roads=groups,totals=totals,checks=checks,qualifies_for_stock=all(checks.values()))


def mac_result(root,players):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    from agent import track_image
    from race_score import read_race_score
    ids=read(HERE/'builds.json')
    labels=read(HERE/'mac-cards.json')
    used=set()
    result={}
    for role in ROLES:
        audit=read(root/(role+'-audit.json'))
        folder=root/('s-'+role)
        assert audit['book']==ids[role]['notebook'] and audit['turns']==audit['matched']
        assert audit['drawn']==2400 and audit['raw'] is None and audit['saved']==0
        links=[]
        for (card,_),tick,automatic in zip(cards(folder),audit['crash_frames'],audit['printed_scores'],strict=True):
            key=card['score_crop']
            points=labels[key]
            assert 0<=card['frame']-tick<4 and type(points) is int and automatic in (None,points)
            links.append(points);used.add(key)
        result[role]=dict(best=max([audit['hud_best'],*links]),crashes=audit['crashes'],crash_frames=audit['crash_frames'],
                          cards=links,complete=audit['complete'],controls=audit['matched'],
                          missing=audit['decision_grid']['unobserved_points'],layout=audit['layout'],
                          lives=across_lives(folder,links,track_image,read_race_score))
    assert used==set(labels) and result['release']['layout']==result['trial']['layout']
    assert result['release']['layout']==read(HERE/'results.json')['roads']['s']['release']['layout']
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('players',type=Path)
    cli.add_argument('--mac',action='store_true')
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    outcome=(mac_result if a.mac else compare)(a.root.resolve(),a.players.resolve())
    path=HERE/('mac-s.json' if a.mac else 'results.json')
    if a.check:
        assert read(path)==outcome
    else:
        path.write_text(json.dumps(outcome,indent=2)+'\n')
    print(outcome.get('checks',outcome))

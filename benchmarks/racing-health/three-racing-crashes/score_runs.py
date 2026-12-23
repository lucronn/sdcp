"""Read the original scorecards and check every single-reply experiment against the baseline."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from choices import KEYS, NAMES
from trace import HERE, HEALTH, read
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import across_lives, cards, parsed, steering
from card_sheet import sheet
from t_assess import keys_at
from pair import save


def runs(root):
    result = [('first',case,root/'first'/case) for case in ('control',*NAMES)]
    if (HERE/'repeats.json').exists():
        for case in read(HERE/'repeats.json'):
            result.append(('repeat',case,root/'repeat'/case))
    return result


def outcome(folder, role, race, identity, labels, track_image, read_race_score):
    row = read(folder/(role+'-audit.json'))
    practice = read(race/'practice.json')
    assert practice['game_s']==row['seconds']==120 and practice['practice_racing_layout']['seed']==473280
    assert practice['notebook_sha256']==row['book']==identity['notebook'] and practice['source_sha256']==identity['agent']
    assert row['matched']==row['turns']==599-row['decision_grid']['unobserved_points']
    assert row['raw'] is None and row['saved']==0 and row['drawn']==2400
    if row['complete']:
        assert row['matched']==599 and row['camera_frames']==2396
    points = []
    for (card,_),crash,auto in zip(cards(race),row['crash_frames'],row['printed_scores'],strict=True):
        value=labels[card['score_crop']]
        assert type(value) is int and value>=0 and auto in (None,value) and 0<=card['frame']-crash<4
        points.append(value)
    assert len(points)==row['crashes']
    peak = practice['racing_peak_picture']
    raw = (race/peak['image']).read_bytes()
    assert sha256(raw).hexdigest()==peak['sha256']
    scene, displayed = read_race_score(track_image(raw))
    assert displayed==peak['score']==row['hud_best']
    assert scene=='racing' or (scene=='menu' and displayed in points)
    lives = across_lives(race,points,track_image,read_race_score)
    return dict(complete=row['complete'],controls=row['matched'],missing=row['decision_grid']['unobserved_points'],
                pictures=row['camera_frames'],crashes=row['crash_frames'],cards=points,
                best=max([row['hud_best'],*points]),final=lives['final_score'],total=lives['total'],layout=row['layout'])


def measure(root, original, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    from agent import race_key_steps, track_image
    from race_score import read_race_score
    builds = read(HERE/'builds.json')
    labels = read(HERE/'labels.json')
    choices = read(HERE/'choices.json')['targets']
    baseline = outcome(original.parent,'trial',original,builds['control'],labels,track_image,read_race_score)
    assert baseline['complete'] and baseline['cards']==[218,214,212] and baseline['crashes']==[765,1529,2291]
    used={c['score_crop'] for c,_ in cards(original)}
    comparisons={}
    for attempt,name,folder in runs(root):
        host=read(folder/'host.json')
        assert host['os']=='Linux' and host['machine']=='x86_64' and host['case']==name
        assert host['stage']['notebook']==builds['control']['notebook'] and host['stage']['verified_files']==102
        assert read(folder/'builds.json')=={'player':builds[name]}
        race=folder/'z3-player'
        row=outcome(folder,'player',race,builds[name],labels,track_image,read_race_score)
        assert row['layout']==baseline['layout']
        used.update(c['score_crop'] for c,_ in cards(race))
        path=steering(original,race)
        row['comparison']=path
        if name=='control':
            row['eligible']=row['complete'] and path['differing_requests']==path['differing_pictures']==0
        else:
            target=choices[name]; tick=target['frame']
            turn=next((t for t in parsed(race,'turns.jsonl') if t['frame']==tick),{})
            current=keys_at(original,tick); expected=[KEYS[m] for m in target['full_price']]
            assert current==[KEYS[m] for m in target['moves']]
            changed=next(i for i,keys in enumerate(expected) if keys!=current[i])
            effect=tick+5+changed
            row.update(frame=tick,first_possible_effect=effect,accepted=keys_at(race,tick),
                       wanted=expected,picture_matches=turn.get('image_sha256')==target['image'])
            row['eligible']=(row['complete'] and row['picture_matches'] and row['accepted']==expected
                             and [turn.get('tool'),turn.get('params')]==['sequence',{'steps':race_key_steps(expected)}]
                             and path['first_different_request']==tick and path['matched_prior_requests']==tick//4-1
                             and path['matched_prior_pictures']>=effect-1)
            if row['eligible']:
                life=sum(c<tick for c in baseline['crashes'])
                assert row['crashes'][:life]==baseline['crashes'][:life]
                end=row['crashes'][life] if len(row['crashes'])>life else 2400
                points=row['cards'][life] if len(row['cards'])>life else row['final']
                row.update(target_life=life+1,end=end,points=points,original_end=baseline['crashes'][life],
                    original_points=baseline['cards'][life],completed_life=len(row['crashes'])>life,
                    improved=end>baseline['crashes'][life] and points>baseline['cards'][life])
        comparisons[attempt+'-'+name]=row
    assert used==set(labels)
    if (HERE/'first-results.json').exists():
        original_attempts=read(HERE/'first-results.json')
        assert baseline==original_attempts['original']
        assert {k:r for k,r in comparisons.items() if k.startswith('first-')}==original_attempts['cases']
    earliest=min((r['frame'] for r in comparisons.values() if r.get('improved')),default=None)
    return dict(original=baseline,cases=comparisons,earliest_improved_request=earliest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','original','source','kit'):
        p.add_argument(name,type=Path)
    p.add_argument('--cards',action='store_true')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    paths=[getattr(a,n).resolve() for n in ('root','original','source','kit')]
    if a.cards:
        all_races=[('archived','selected',paths[1])] + [(label,name,folder/'z3-player') for label,name,folder in runs(paths[0])]
        sheet(paths[0],HERE/'scorecards.png',races=all_races)
    else:
        result=measure(*paths)
        if a.check:
            assert result==read(HERE/'results.json')
        else:
            save(HERE/'results.json',result)
        print([(k,r['eligible'],r.get('end'),r.get('points'),r['best'],len(r['crashes'])) for k,r in result['cases'].items()])

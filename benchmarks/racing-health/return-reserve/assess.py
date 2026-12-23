"""Rebuild each policy's actual decisions, read visible scores and compare the registered pairs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from races import COURSES,HERE
from pair import camera_opening,inspect,read,save
from probe import build_case
from probe_results import parsed,timeline
from single import selected,intervention
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from results import across_lives
from race_scorecards import cards


def inputs(root):
    for road in COURSES:
        for role in ('release','trial'):
            yield road,role,root/'linux'/road/(road+'-'+role)
    for role in ('release','trial'):
        yield 'mac-s',role,root/'mac-s'/('s-'+role)
    for case in selected():
        yield case,'player',root/'moves'/case/'s-player'


def measure(race,source,kit,id_file,role,labels):
    sys.path[:0]=[str(source),str(kit)]
    from agent import track_image
    from race_score import read_race_score
    identity=read(id_file)
    if role!='player':
        identity=identity[role]
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==identity['agent']
    report=inspect(race,role,builds={role:identity},include_crashes=True)
    receipt=read(race/'practice.json')
    peak=receipt['racing_peak_picture']
    raw=(race/peak['image']).read_bytes()
    assert sha256(raw).hexdigest()==peak['sha256']
    assert read_race_score(track_image(raw))==('racing',peak['score'])
    assert peak['score']==receipt['racing']['best_visible']
    labels=read(labels)
    points=[]
    for (card,_),crash,automatic in zip(cards(race),report['native_crashes'],receipt['racing']['completed_scores'],strict=True):
        assert 0<=card['frame']-crash['frame']<4
        value=labels[card['score_crop']]
        assert type(value) is int and value>=0 and automatic in (None,value)
        points.append(value)
    assert len(points)==report['game_overs'] and report['turns']==report['matched']
    assert report['raw'] is None and report['saved']==0
    lives=across_lives(race,points,track_image,read_race_score)
    return dict(complete=report['complete'],controls=report['matched'],missing=receipt['decision_grid']['unobserved_points'],
                drawn=report['drawn'],native_frames=report['native_frames'],seed=report['course'],
                layout=camera_opening(race,receipt)['layout_sha256'],peak=peak['score'],best=max([peak['score'],*points]),
                crashes=len(points),crash_frames=[r['frame'] for r in report['native_crashes']],
                cards=points,lives=lives,first_life=points[0] if points else lives['final_score'],
                stripe_frames=report['counts'])


def steering(a,b):
    turns=[[r for r in parsed(folder,'turns.jsonl')] for folder in (a,b)]
    cameras=[timeline(parsed(folder,'packets.jsonl')) for folder in (a,b)]
    left,right=({r['frame']:[r['tool'],r['params']] for r in ts} for ts in turns)
    ticks=sorted(left.keys()|right.keys())
    different_requests=[t for t in ticks if left.get(t)!=right.get(t)]
    diff=next(iter(different_requests),None)
    frames=sorted(cameras[0].keys()|cameras[1].keys())
    different_pictures=[t for t in frames if cameras[0].get(t)!=cameras[1].get(t)]
    photo=next(iter(different_pictures),None)
    return dict(first_different_request=diff,first_different_picture=photo,
                differing_requests=len(different_requests),differing_pictures=len(different_pictures),
                last_different_request=different_requests[-1] if different_requests else None,
                last_different_picture=different_pictures[-1] if different_pictures else None,
                matched_prior_requests=next((i for i,t in enumerate(ticks) if t==diff),len(ticks)),
                matched_prior_pictures=next((i for i,t in enumerate(frames) if t==photo),len(frames)),
                picture_at_request=[cam.get(diff) for cam in cameras] if diff is not None else None)


def common_first_life(folders, reports, comparison, players):
    first = comparison['first_different_request']
    if first is None:
        return None
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    start=first+5
    timelines=[timeline(parsed(folder,'packets.jsonl')) for folder in folders]
    last=min((*[r['crash_frames'][0]-1 for r in reports if r['crash_frames']],
              *[max(photos) for photos in timelines]))
    if last<start:
        return None
    samples=[]
    for folder,photos in zip(folders,timelines,strict=True):
        counts={'green':0,'purple':0,'unknown':0,'missing':0}
        score=None
        for tick in range(start,last+1):
            key=photos.get(tick)
            if key is None:
                counts['missing']+=1
                continue
            raw=(folder/'pictures'/(key+'.jpg')).read_bytes()
            assert sha256(raw).hexdigest()==key
            image=track_image(raw)
            scene,points=read_race_score(image)
            counts[(read_racing_line(image) if scene=='racing' else None) or 'unknown']+=1
            if tick==last:
                score=points
        samples.append(dict(stripe=counts,last_score=score))
    return dict(first=start,last=last,ticks=last-start+1,release=samples[0],changed=samples[1])


def outcome(root,players):
    ids=read(HERE/'builds.json')
    rows={}
    used_labels=set()
    with TemporaryDirectory() as temp:
        work=Path(temp)
        for group,role,race in inputs(root):
            used_labels.update(card['score_crop'] for card,_ in cards(race))
            if role=='player':
                instrument=work/group
                stage=work/'base'
                if not stage.exists():
                    stage.mkdir()
                    for name,src in (('source','release'),('kit','kit')):
                        (stage/name).symlink_to(players/src,target_is_directory=True)
                identity=build_case(stage,instrument,group,intervention)
                id_file=race.parent/'identity.json'
                assert identity==read(id_file)
                source=instrument/'player'
            else:
                id_file=HERE/'builds.json'
                source=players/role
            data=json.loads(subprocess.check_output([sys.executable,__file__,'--row',race,source,players/'kit',
                                                     id_file,role,HERE/'card-labels.json']))
            if group in COURSES or group=='mac-s':
                hosted=read(race.parent/(role+'-audit.json'))
                assert (data['controls'],data['crash_frames'],data['layout'],data['complete'])==(
                    hosted['matched'],hosted['crash_frames'],hosted['layout'],hosted['complete'])
            road=group if group in COURSES else 's'
            assert data['seed']==(COURSES[road][0] or 'stock') and data['drawn']==COURSES[road][1]*20
            if group in COURSES:
                host=read(race.parent/'host.json')
                assert host['os']=='Linux' and host['machine']=='x86_64'
                assert host['stage']['verified_files']==102 and host['stage']['notebook']==ids['release']['notebook']
                assert host['order'][0]==COURSES[road][2]
            elif group=='mac-s':
                assert read(race.parent/'host.json')['order']==['release','trial']
            rows.setdefault(group,{})[role]=data
    assert set(read(HERE/'card-labels.json'))==used_labels
    comparisons={}
    for group in (*COURSES,'mac-s'):
        road='s' if group=='mac-s' else group
        folder=root/'mac-s' if group=='mac-s' else root/'linux'/group
        comparisons[group]=steering(folder/(road+'-release'),folder/(road+'-trial'))
        assert rows[group]['release']['layout']==rows[group]['trial']['layout']
        if road=='s':
            comparisons[group]['shared_first_life']=common_first_life(
                (folder/(road+'-release'),folder/(road+'-trial')),(rows[group]['release'],rows[group]['trial']),
                comparisons[group],players)
    base=root/'linux/s/s-release'
    for case,sample in selected().items():
        race=root/'moves'/case/'s-player'
        assert rows[case]['player']['layout']==rows['s']['release']['layout']
        comp=steering(base,race)
        t=sample['frame']
        turns={r['frame']:r for r in parsed(race,'turns.jsonl')}
        choice=turns.get(t,{})
        match=(choice.get('image_sha256')==sample['image'] and [choice.get('tool'),choice.get('params')]==sample['trial'])
        packet=next((p for p in parsed(race,'packets.jsonl') if p['frame']==t+4),None)
        accepted=bool(packet and (packet.get('last_action') or {}).get('ok'))
        cleared=bool(packet and all(not step['keys'] for step in packet['program']
                                    if step['start_frame']<t+8 and step['end_frame']>t+4))
        comp.update(expected_frame=t,substitution_seen=match,accepted=accepted,empty_four_ticks=cleared,
                    matched_to_effect=comp['matched_prior_pictures']>=t+4 and comp['first_different_request']==t)
        comp['shared_first_life']=common_first_life((base,race),(rows['s']['release'],rows[case]['player']),comp,players)
        comparisons[case]=comp
    checks=dict(clocks=all(r['complete'] for key in COURSES for r in rows[key].values()),
                s_crash_free=rows['s']['trial']['crashes']==0,
                s_score=rows['s']['trial']['best']>=rows['s']['release']['best'])
    for road in ('t','stock'):
        checks[road+'_score']=rows[road]['trial']['best']>=rows[road]['release']['best']
        checks[road+'_crashes']=rows[road]['trial']['crashes']<=rows[road]['release']['crashes']
    cross_host={role:steering(root/'linux/s'/('s-'+role),root/'mac-s'/('s-'+role)) for role in ('release','trial')}
    return dict(races=rows,comparisons=comparisons,cross_host=cross_host,checks=checks,
                qualifies_for_more_roads=all(checks.values()))


if __name__=='__main__':
    if sys.argv[1:2]==['--row']:
        race,source,kit,id_file,role,labels=sys.argv[2:]
        print(json.dumps(measure(Path(race),Path(source),Path(kit),Path(id_file),role,Path(labels))))
    else:
        p=argparse.ArgumentParser(description=__doc__)
        p.add_argument('root',type=Path);p.add_argument('players',type=Path);p.add_argument('--check',action='store_true')
        a=p.parse_args()
        out=outcome(a.root.resolve(),a.players.resolve())
        if a.check:assert read(HERE/'results.json')==out
        else:save(HERE/'results.json',out)
        print(out['checks'],flush=True)

"""Replay the hosted decisions and check each scored race against its recorded pixels and controls."""
import json
from collections import Counter, namedtuple
from statistics import mean, median
from types import SimpleNamespace

from archive_check import Film, HERE, finish_labels, hud_confirm, load, score
from guard import PendingDriver, steering
from live import SEEDS, has_space, outcomes, packet
from matched import check_warmup, validate_decision
from restart import RestartDriver

ORDER=[('a','guard'),('a','local'),('a','offline'),('b','offline'),('b','local'),('b','guard')]
Action=namedtuple('Action','tool params')


def observation(film,row):
    f=row['frame']
    def pictures(key):
        return [(n/20,film.jpeg(n)) for n,_ in row[key]]
    return SimpleNamespace(frame=f,image=film.jpeg(f),frames=pictures('strip'),history=pictures('history'),
                           info={'fps':20},held=row['held'],program=row['program'],last_action=row['previous_receipt'])


class Playback:
    """Use the recorded service completion time when running the original polling logic."""
    def __init__(self, answers):
        self.answers=answers
        self.boundaries=set()

    def submit(self, fn):
        source=self.driver.source
        a=self.answers[source['id']-1]
        assert (source['id'],source['frame'],list(source['screen']))==(a['id'],a['frame'],a['screen'])
        def done():
            row=self.row
            if a['ready_ns']<=row['seen_ns']:
                return True
            if a['ready_ns']>row['returned_ns']:
                return False
            self.boundaries.add((row['frame'],a['id']))
            return a['id'] in [row['event'].get(k) for k in ('finished','discarded')]
        return SimpleNamespace(done=done,result=lambda:a)

    def shutdown(self,wait=True):
        pass


def verify_held(film):
    changes={r['receipt']['frame']+1:r['action'] for r in film.decisions
             if r['receipt'].get('ok') and r['action'][0]!='skip'}
    program=[];start=0
    for n,_,_,_,keys in film.frames:
        if n in changes:
            tool,params=changes[n]
            start=n
            if tool=='press_key':
                assert params=={'key':'Space'}
                program=[['Space']]*2
            else:
                assert tool=='sequence'
                program=[sorted(s['keys']) for s in params['steps'] for _ in range(s['duration_frames'])]
        offset=n-start
        assert sorted(keys)==(program[offset] if offset<len(program) else []),(film.folder,n,keys)


def audit_course(c,p,turns,tiers):
    film=Film(HERE/'races'/c/p)
    result=film.result
    assert result['policy']==p and result['seed']==SEEDS[c]
    assert result['frames']==len(film.frames)==1200 and result['game_s']==60
    assert result['render']['wall_capped_s'] is None and not any(result['render'][k] for k in ('hangs','input_timeouts'))
    expected=None if p=='guard' else load(HERE/'notebook-identity.json')['sources']['agent.py']
    assert result['notebook_sha256']==expected
    answers=load(film.folder/'answers.json')
    assert [a['id'] for a in answers]==list(range(1,len(answers)+1))
    assert result['requests']==len(answers)<=30
    rows={r['frame']:r for r in film.decisions}
    assert len(rows)==len(film.decisions) and list(rows)==sorted(rows)
    points=film.optical()
    labels=finish_labels(film,points)
    cards=outcomes(film,points,answers,labels)
    driver=None
    playback=Playback(answers)
    if p=='offline':
        assert not answers and not (film.folder/'warmup.json').exists()
    else:
        check_warmup(load(film.folder/'warmup.json'),turns,tiers)
        for a in answers:
            f=a['frame'];r=rows[f];m=a['model']
            assert m['photo']==r['photo']==film.digest(f) and tuple(a['screen'])==points[f-1][1:]
            assert r['seen_ns']<=a['dispatch_ns']<=r['returned_ns'] and a['ready_ns']>a['dispatch_ns']
            validate_decision(dict(**m,frame=f,action=a['move'],seen_ns=a['dispatch_ns'],ready_ns=a['ready_ns']),
                              film.jpeg(f),'measurements',turns,tiers,r['held']['keys'],r['program'],True)
        assert all(a['ready_ns']<=b['dispatch_ns'] for a,b in zip(answers,answers[1:]))
        driver=(RestartDriver(None,Action,lambda _:Action('press_key',{'key':'Space'})) if p=='local'
                else PendingDriver(None,Action,guard=True))
        driver.pool.shutdown()
        playback.driver=driver
        driver.pool=playback
    retired={};restarts=[];late=[];continuing=[];prior=None;inputs=Counter()
    for f,row in rows.items():
        ack=row['receipt'];ev=row['event']
        assert f%4==0 and row['seen_ns']<=row['returned_ns']<=row['ack_ns']
        packet(film,row)
        if prior is not None:
            assert prior['receipt']['frame']==f and prior['ack_ns']<=row['seen_ns']
            assert row['previous_receipt']=={k:v for k,v in prior['receipt'].items() if k!='wall_at_s'}
        else:
            assert f==4 and not row['previous_receipt']
        if ack.get('ok'):
            assert not ack.get('error') and ack['tool']==row['action'][0]
            assert f<=ack['run_frame']<=ack['received_frame']<ack['frame']<=1200 and ack['frame']%4==0
            if ack['tool']!='skip':
                inputs['applied']+=1
                inputs['with_space']+=int(has_space(row))
        else:
            assert row is film.decisions[-1] and (ack.get('missed_end') or ack.get('error')=='episode is stopped')
        if driver:
            playback.row=row
            move=driver.step(observation(film,row),[])
            assert driver.event==ev and list(move)==row['action'],(c,p,f,ev,driver.event)
        else:
            assert ev=={'kind':'offline'}
        if ev['kind']=='local-restart':
            card=next((i for i,k in enumerate(cards) if k['first']<f<=k['last']),None)
            a=ack.get('frame') if ack.get('ok') else None
            valid=(card is not None and f in labels and labels.get(f-1)==labels[f])
            applied_on_card=a is not None and valid and cards[card]['first']<=a<=cards[card]['last'] and a in labels
            held=a+1 if a is not None and a<1200 and 'Space' in film.frames[a][4] else None
            restarts.append(dict(source=f,applied=a,held=held,score=labels.get(f),card=card,valid=valid,
                                 applied_on_card=applied_on_card,retry=ev['retry'],invalidated=ev.get('invalidated')))
        if 'invalidated' in ev:
            rid=ev['invalidated']
            assert rid not in retired
            a=answers[rid-1]
            retired[rid]=dict(id=rid,source=a['frame'],retired=f,response=a['model']['raw_action'],discarded=None,
                              ready_ns=a['ready_ns'],source_mode=a['screen'][0])
            if steering(a['move']) and not any(a['frame']<=n<=f for n in labels):
                continuing.append(rid)
        if 'discarded' in ev:
            r=retired[ev['discarded']]
            assert r['discarded'] is None and r['ready_ns']<=row['returned_ns']
            r.update(discarded=f,discarded_screen=points[f-1][1])
        if ev['kind']=='forwarded' and ev['finished'] in retired:
            late.append(ev['finished'])
        if ev['kind']=='expired' and steering(answers[ev['finished']-1]['move']):
            if not any(answers[ev['finished']-1]['frame']<=n<=f for n in labels):
                continuing.append(ev['finished'])
        prior=row
    pending=driver.source['id'] if driver and driver.pending is not None else None
    if driver:
        assert driver.requests==len(answers)
        driver.close()
        assert driver.completed==answers
    verify_held(film)
    accepted=[r for r in restarts if r['applied'] is not None]
    return dict(score=score(film,confirm_missing_hud=hud_confirm),requests=len(answers),callbacks=len(rows),
                unsampled=299-len(rows),frames=len(points),inputs=dict(inputs),finishes=cards,restarts=restarts,
                retired=list(retired.values()),forwarded_after_restart=late,continuing_steering_lost=continuing,
                pending_at_end=pending,boundary_polls=sorted(map(list,playback.boundaries)),
                false_restarts=sum(not r['valid'] or (r['applied'] is not None and not r['applied_on_card']) for r in restarts),
                duplicate_restarts=len(accepted)-len({r['card'] for r in accepted}),
                unobserved_space=sum(r['held'] is None for r in accepted))


def audit():
    rows=[json.loads(l) for l in (HERE/'schedule.jsonl').read_text().splitlines()]
    assert [(r['course'],r['policy']) for r in rows if r['exit']==0]==ORDER
    assert [(i,r['course'],r['policy'],r['exit']) for i,r in enumerate(rows) if r['exit']] == [(1,'a','local',1)]
    launch=load(HERE/'launch-check.json')
    assert launch['source']==load(HERE/'notebook-identity.json')['sources']['agent.py']
    assert launch['game_frames']==launch['game_actions']==launch['model_calls']==0
    assert all(r['start_ns']<r['end_ns'] for r in rows)
    assert all(a['end_ns']<=b['start_ns'] for a,b in zip(rows,rows[1:]))
    turns=set();tiers=set()
    races={f'{c}/{p}':audit_course(c,p,turns,tiers) for c,p in ORDER}
    assert len(tiers)==1
    lanes={}
    for p in ('guard','local','offline'):
        runs=[races[f'{c}/{p}'] for c in SEEDS]
        cards=[k for r in runs for k in r['finishes']]
        caps=[k['capped_wait_ms'] for k in cards if k['capped_wait_ms'] is not None]
        waits=[k['wait_ms'] for k in cards if k['wait_ms'] is not None]
        lanes[p]=dict(peaks=[r['score']['peak'] for r in runs],finishes=len(cards),resumed=len(waits),
                      missing_followup=len(cards)-len(caps),mean_capped_ms=round(mean(caps),3) if caps else None,
                      median_observed_ms=median(waits) if waits else None,longest_observed_ms=max(waits,default=None),
                      inputs=sum(r['inputs'].get('applied',0) for r in runs),requests=sum(r['requests'] for r in runs),
                      sampled=sum(r['callbacks'] for r in runs),unsampled=sum(r['unsampled'] for r in runs),
                      local_restarts=sum(len(r['restarts']) for r in runs),retired=sum(len(r['retired']) for r in runs),
                      discarded=sum(v['discarded'] is not None for r in runs for v in r['retired']))
    prev,local=lanes['guard'],lanes['local']
    candidates=[races[c+'/local'] for c in SEEDS]
    criteria=dict(accurate=local['local_restarts']>0 and all(not any(r[k] for k in
                  ('false_restarts','duplicate_restarts','unobserved_space')) for r in candidates),
                  no_old_reply=all(not r['forwarded_after_restart'] for r in candidates),
                  no_continuing_loss=all(not r['continuing_steering_lost'] for r in candidates),
                  faster=None not in (local['mean_capped_ms'],prev['mean_capped_ms']) and local['mean_capped_ms']<prev['mean_capped_ms'],
                  neither_peak_fell=all(a>=b for a,b in zip(local['peaks'],prev['peaks'])))
    first,second=[Film(HERE/'races'/course/'offline') for course in SEEDS]
    other={r['frame']:r for r in second.decisions}
    common=[r for r in first.decisions if r['frame'] in other]
    overlap=dict(identical_pictures=sum(a[3]==b[3] for a,b in zip(first.frames,second.frames,strict=True)),
                 different_held_key_frames=sum(a[4]!=b[4] for a,b in zip(first.frames,second.frames,strict=True)),
                 matched_callback_frames=len(common),identical_choices=sum(r['action']==other[r['frame']]['action'] for r in common))
    return dict(races=races,lanes=lanes,criteria=criteria,passes=all(criteria.values()),offline_course_overlap=overlap,
                service=list(next(iter(tiers))),distinct_hosted_turns_including_warmups=len(turns))


if __name__=='__main__':
    data=audit()
    assert data==load(HERE/'live-results.json')
    native=load(HERE/'native-check.json')
    assert native['streams']==load(HERE/'film.json')['source_hashes']
    assert native['notebook_source_sha256']==load(HERE/'notebook-identity.json')['sources']['agent.py']
    assert native['hosted_decisions']==sum(r['requests'] for r in data['races'].values())
    assert native['hosted_decisions']+native['warmups']==data['distinct_hosted_turns_including_warmups']
    for key,r in data['races'].items():
        assert native['notebook_decisions_replayed'][key]==(r['callbacks'] if key.endswith('/offline') else len(r['restarts']))
    print(json.dumps({k:v for k,v in data.items() if k!='races'},indent=2))

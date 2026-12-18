"""Rebuild the inputs, request timings, controls, pictured restarts and scores of all four live runs."""
import json
from itertools import groupby
from hashlib import sha256
from io import BytesIO
from PIL import Image
from statistics import mean, median

from archive import Film, HERE, edge_cases, finish_score, load, probe, retrospective, screen, should_expire, steering
from matched import check_warmup, validate_decision
from replay import keys_after_application
from verify import score
from hud import confirm

SEEDS={'a':3204097415,'b':1439506052}
ORDER=[('a','forward'),('a','guard'),('b','guard'),('b','forward')]


def mid(values):
    return round(median(values),3) if values else None


def packet(film,row):
    f=row['frame']
    assert row['strip'] and row['strip'][-1]==[f,row['photo']]
    for strip in (row['strip'],row['history']):
        assert all(n<=f and film.digest(n)==h for n,h in strip)
        assert all(a[0]<b[0] for a,b in zip(strip,strip[1:]))
    assert [n for n,h in row['strip']]==list(range(f-3,f+1))
    return [(n,film.jpeg(n)) for n,h in row['strip'][-2:]]


def finish_labels(film,points):
    """Use independent printed-card evidence at application, including unread model digits."""
    originals={r['frame']:r for r in load(film.folder/'printed.json') if r['kind']=='card'}
    patches={}
    def patch(n):
        digest=film.digest(n)
        if digest not in patches:
            with Image.open(BytesIO(film.jpeg(n))) as im:
                patches[digest]=sha256(im.crop((160,231,480,310)).tobytes()).digest()
        return patches[digest]
    prior=None
    labels={}
    for kind,group in groupby(points,key=lambda item:item[1]):
        section=list(group)
        if kind=='menu' and prior=='racing':
            example=min(section[0][0]+2,section[-1][0]);printed=originals[example]['score']
            for n,_,v in section:
                if v is not None:
                    assert v==printed
                if v==printed or patch(n)==patch(example):
                    labels[n]=printed
        prior=kind
    return labels


def on_card(labels,f):
    return f in labels and labels.get(f+1)==labels[f]


def has_space(row):
    if row['action'][0]=='press_key':
        return row['action'][1]['key']=='Space'
    return any('Space' in s['keys'] for s in row['action'][1].get('steps',[]))


def outcomes(film,points,turns,labels):
    by={r['frame']:r for r in film.decisions}
    cards=[]
    last=None
    for kind,group in groupby(points,key=lambda item:item[1]):
        section=list(group)
        if last=='racing' and kind=='menu':
            start=section[0][0];end=section[-1][0]
            resumed=end+1 if end<len(points) and points[end][1]=='racing' else None
            confirmed=next((n+1 for n,k,v in section if on_card(labels,n)),None)
            delivered=[r for r in film.decisions if start<r['frame']<=end]
            fresh_packet=next((r['frame'] for r in delivered if on_card(labels,r['frame']-1)),None)
            readable=next((r['frame'] for r in delivered if finish_score(r['frame'],film.jpeg(r['frame']),
                           [(n,film.jpeg(n)) for n,_ in r['strip'][-2:]]) is not None),None)
            request=next((ans for ans in turns if fresh_packet is not None and fresh_packet<=ans['frame']<=end),None)
            restart=None
            for r in film.decisions:
                ack=r['receipt'];a=ack.get('frame')
                if not ack.get('ok') or a is None or not start<=a<=end or not has_space(r):
                    continue
                # Confirm a real Space down before the road reappeared.
                stop=next((v['receipt']['frame'] for v in film.decisions if v['receipt'].get('ok') and
                           v['receipt']['frame']>a and v['action'][0]!='skip'),len(points))
                held=next((n for n in range(a+1,min(stop,resumed or end)+1) if 'Space' in film.frames[n-1][4]),None)
                if held is not None:
                    restart=dict(accepted=a,held=held)
                    break
            delay=resumed-start if resumed is not None else None
            followup=len(points)-start
            capped=min(80,delay)*50 if delay is not None else (4000 if followup>=80 else None)
            cards.append(dict(first=start,last=end,confirmed_at=confirmed,confirmed_packet=fresh_packet,digit_confirmed_packet=readable,
                restart=restart,resumed=resumed,wait_ms=delay*50 if delay is not None else None,
                restart_wait_ms=(restart['accepted']-start)*50 if restart else None,capped_wait_ms=capped,
                censored=resumed is None,followup_ms=followup*50,fresh_request=request['id'] if request else None,
                fresh_dispatch_ms=round((request['dispatch_ns']-by[fresh_packet]['seen_ns'])/1e6,3) if request else None,
                confirmation_to_request_game_ms=(request['frame']-confirmed)*50 if request and confirmed else None,
                fresh_ready_ms=round((request['ready_ns']-by[fresh_packet]['seen_ns'])/1e6,3) if request else None))
        last=kind
    return cards


def audit_race(course,policy,ids,tiers):
    film=Film(HERE/'races'/course/policy)
    res=film.result
    assert res['policy']==policy and res['seed']==SEEDS[course] and res['frames']==len(film.frames)==1200
    assert res['game_s']==60 and res['render']['wall_capped_s'] is None
    assert not res['render']['hangs'] and not res['render']['input_timeouts']
    check_warmup(load(film.folder/'warmup.json'),ids,tiers)
    answers=load(film.folder/'answers.json')
    assert [a['id'] for a in answers]==list(range(1,len(answers)+1))
    assert len(answers)==res['requests']<=30
    by_id={a['id']:a for a in answers}
    points=film.optical()
    assert len(points)==1200
    labels=finish_labels(film,points)
    by={r['frame']:r for r in film.decisions}
    assert len(by)==len(film.decisions) and list(by)==sorted(by) and list(by)[:2]==[4,8]
    for a in answers:
        f=a['frame'];r=by[f];m=a['model']
        assert m['photo']==r['photo']==film.digest(f) and tuple(a['screen'])==points[f-1][1:]
        assert r['seen_ns']<=a['dispatch_ns']<=r['returned_ns'] and a['ready_ns']>a['dispatch_ns']
        validator=dict(**m,frame=f,action=a['move'],seen_ns=a['dispatch_ns'],ready_ns=a['ready_ns'])
        validate_decision(validator,film.jpeg(f),'measurements',ids,tiers,r['held']['keys'],r['program'],True)
    asked=0;pending=None;previous=None
    events=[]
    for row in film.decisions:
        f=row['frame'];ev=row['event'];ack=row['receipt'];kind=ev['kind']
        assert f%4==0 and row['seen_ns']<=row['returned_ns']<=row['ack_ns']
        strip=packet(film,row)
        if previous:
            assert previous['receipt']['frame']==f and previous['ack_ns']<=row['seen_ns']
        if ack.get('ok'):
            assert ack['tool']==row['action'][0] and f<ack['frame']<=1200 and ack['frame']%4==0
            assert f<=ack['run_frame']<=ack['received_frame']<=ack['frame']
        else:
            assert row is film.decisions[-1] and (ack.get('missed_end') or ack.get('error')=='episode is stopped')
        if f in (4,8):
            assert kind=='shared-start' and row['action']==['press_key',{'key':'Space'}]
            row['shared_start']=True
        elif kind in ('expired','forwarded'):
            assert pending==ev['finished']
            a=by_id[pending];pending=None
            assert a['ready_ns']<=row['returned_ns'] and a['frame']<f
            seen=finish_score(f,film.jpeg(f),strip)
            signal=should_expire(a['screen'],a['move'],seen)
            expired=(policy=='guard' and signal)
            assert ev['screen_score']==seen and ev['eligible_to_expire']==signal and (kind=='expired')==expired
            assert row['action']==(['skip',{}] if expired else a['move'])
            applied=ack.get('frame') if ack.get('ok') else None
            road_arrow=a['screen'][0]=='racing' and steering(a['move'])
            actual=on_card(labels,applied) if applied is not None else None
            events.append(dict(id=a['id'],source=a['frame'],decision=f,applied=applied,road_arrow=road_arrow,
                         signal=signal,expired=expired,score=seen,
                         input_screen=points[applied-1][1] if applied else None,
                         stale_applied=bool(not expired and road_arrow and actual),
                         useful_lost=bool(expired and applied and points[applied-1][1]=='racing'),
                         withheld_unconfirmed=bool(expired and not actual),
                         source_age_ms=(f-a['frame'])*50,
                         latest_age_at_application_ms=(applied-f)*50 if applied else None))
        else:
            assert kind=='poll' and row['action']==['skip',{}]
        if ev.get('asked') is not None:
            assert pending is None and kind in ('poll','expired')
            asked+=1;pending=asked
            assert ev['asked']==asked and by_id[asked]['frame']==f
        elif kind=='expired':
            assert asked==30
        previous=row
    assert asked==len(answers)
    assert all(a['ready_ns']<=b['dispatch_ns'] for a,b in zip(answers,answers[1:]))
    assert len(events)+int(pending is not None)==len(answers)
    keys_after_application(film)
    cards=outcomes(film,points,answers,labels)
    return dict(score=score(film,confirm_missing_hud=confirm),frames=len(points),callbacks=len(by),unsampled=299-len(by),
                labelled_finish_frames=len(labels),digit_unread_on_labelled_finish=sum(points[n-1][2] is None for n in labels),
                requests=asked,pending_at_end=pending,observed_finishes=cards,events=events,
                stale_applied=sum(e['stale_applied'] for e in events),withheld=sum(e['expired'] for e in events),
                useful_lost=sum(e['useful_lost'] for e in events),
                withheld_unconfirmed=sum(e['withheld_unconfirmed'] for e in events),
                fresh_calls_at_expiry=sum(r['event']['kind']=='expired' and 'asked' in r['event'] for r in film.decisions))


def audit():
    ids=set();tiers=set()
    schedule=[json.loads(s) for s in (HERE/'schedule.jsonl').read_text().splitlines()]
    assert [(s['course'],s['policy']) for s in schedule]==ORDER
    assert all(s['exit']==0 and s['start_ns']<s['end_ns'] for s in schedule)
    assert all(a['end_ns']<=b['start_ns'] for a,b in zip(schedule,schedule[1:]))
    races={f'{c}/{p}':audit_race(c,p,ids,tiers) for c,p in ORDER}
    assert len(tiers)==1
    lanes={}
    for p in ('forward','guard'):
        subset=[races[f'{c}/{p}'] for c in SEEDS]
        cards=[card for run in subset for card in run['observed_finishes']]
        cap=[r['capped_wait_ms'] for r in cards if r['capped_wait_ms'] is not None]
        res={k:sum(r[k] for r in subset) for k in ('requests','stale_applied','useful_lost','withheld','withheld_unconfirmed','fresh_calls_at_expiry','callbacks','unsampled')}
        events=[e for run in subset for e in run['events']]
        res.update(median_model_source_age_ms=mid([e['source_age_ms'] for e in events]),
                   median_latest_picture_age_ms=mid([e['latest_age_at_application_ms'] for e in events if e['applied']]),
                   peak_sum=sum(r['score']['peak'] for r in subset),finishes=len(cards),
                   right_censored=sum(r['censored'] for r in cards),short_followup=len(cards)-len(cap),
                   mean_capped_ms=round(mean(cap),3) if cap else None,
                   median_restart_ms=mid([r['restart_wait_ms'] for r in cards if r['restart']]),
                   median_next_road_ms=mid([r['wait_ms'] for r in cards if not r['censored']]),
                   median_fresh_dispatch_ms=mid([r['fresh_dispatch_ms'] for r in cards if r['fresh_dispatch_ms'] is not None]),
                   median_fresh_answer_ms=mid([r['fresh_ready_ms'] for r in cards if r['fresh_ready_ms'] is not None]))
        lanes[p]=res
    a,b=lanes['forward'],lanes['guard']
    criteria=dict(fewer_stale=b['stale_applied']<a['stale_applied'],no_useful_loss=b['useful_lost']==0 and b['withheld_unconfirmed']==0,
                  faster_recovery=None not in (a['mean_capped_ms'],b['mean_capped_ms']) and b['mean_capped_ms']<a['mean_capped_ms'],
                  neither_course_fell=all(races[f'{c}/guard']['score']['peak']>=races[f'{c}/forward']['score']['peak'] for c in SEEDS))
    return dict(races=races,lanes=lanes,criteria=criteria,passes=all(criteria.values()),service=list(next(iter(tiers))),
                distinct_hosted_turns_including_warmups=len(ids))


def verify_clip(result):
    from hashlib import sha256
    import math
    chosen=next(((c,e) for c in SEEDS for e in result['races'][f'{c}/guard']['events'] if e['expired']),None)
    if chosen is None:
        assert not (HERE/'clip.json').exists()
        return
    c,e=chosen
    clip=load(HERE/'clip.json')
    film=Film(HERE/'races'/c/'guard')
    assert (clip['course'],clip['event'],clip['score'],clip['decision'],clip['frozen'])==(c,e['id'],e['score'],e['decision'],e['source'])
    f,l=max(e['source'],e['decision']-40),min(1200,e['decision']+100)
    assert (clip['first'],clip['last'])==(f,l)
    assert clip['pictures']==[film.digest(n) for n in (e['source'],e['decision'],f,l)]
    assert clip['model_reply']==load(film.folder/'answers.json')[e['id']-1]['model']['raw_action']
    assert int(clip['stream']['nb_read_frames'])==l-f+1 and clip['stream']['codec_name']=='h264'
    assert math.isclose(float(clip['stream']['duration']),(l-f+1)/20,abs_tol=.00001)
    assert set(clip['downloads'])=={'finish-before-steering.mp4','finish-before-steering.jpg'}
    for name,digest in clip['downloads'].items():
        assert sha256((HERE.parents[1]/'media'/name).read_bytes()).hexdigest()==digest


if __name__=='__main__':
    result=audit()
    assert result==load(HERE/'live-results.json')
    verify_clip(result)
    print(json.dumps({k:v for k,v in result.items() if k!='races'},indent=2))

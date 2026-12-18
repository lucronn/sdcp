"""Replay every old road-steering receipt at its last pre-application decision point."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from guard import HERE, finish_score, screen, should_expire, steering
sys.path.insert(0,str(HERE.parent/'held-out-racing'))
from replay import Film, steering_received_on_a_result_card
from matched import load

PRIOR=HERE.parent/'held-out-racing'


def probe():
    folder=HERE/'probe';data=load(folder/'probe.json')
    trace=data['trace']
    for row in trace:
        f=row['frame']
        assert row['image']==sha256((folder/f'{f}.jpg').read_bytes()).hexdigest()
        assert row['frames'][-1]==[f,row['image']] and row['unchanged_at_return']
        assert row['seen_ns']<=row['ready_ns']<=row['ack_ns'] and row['ack']['ok']
    assert all(a['ack']['frame']==b['frame'] and a['ack_ns']<=b['seen_ns'] for a,b in zip(trace,trace[1:]))
    slow,nxt=trace[2:]
    assert slow['action']==['skip',{}] and slow['image']!=nxt['image'] and nxt['frame']-slow['frame']>=16
    return dict(held_frame=slow['frame'],next_frame=nxt['frame'],held_ms=round((slow['ready_ns']-slow['seen_ns'])/1e6,3),
                game_age_ms=(nxt['frame']-slow['frame'])*50)


def retrospective():
    rows=[];missing=[]
    for course in ('a','b'):
        for pair in (1,2):
            for lane in ('screenshot','measurements'):
                name=f'{pair}-{lane}'
                film=Film(PRIOR/'races'/course/name)
                original={v['seen'] for v in steering_received_on_a_result_card(film)}
                found=set()
                for row in film.decisions:
                    if not steering(row['action']) or 'format_error' in row:
                        continue
                    f=row['frame'];s=screen(film.jpeg(f))
                    if s[0]!='racing':
                        continue
                    ack=row['receipt']
                    if not ack.get('ok') or ack['frame']>=len(film.frames):
                        missing.append(dict(course=course,trial=name,source=f,receipt=ack.get('frame')))
                        continue
                    a=ack['frame'];n=a-4
                    old1,old2=screen(film.jpeg(a)),screen(film.jpeg(a+1))
                    stale=old1[0]=='menu' and old1[1] is not None and old1==old2
                    if stale:
                        found.add(f)
                    strip=[(i,film.jpeg(i)) for i in (n-1,n)]
                    score=finish_score(n,film.jpeg(n),strip) if n>f else None
                    withheld=should_expire(s,row['action'],score)
                    rows.append(dict(course=course,trial=name,source=f,grid=n,applied=a,
                                     source_screen=s[0],source_points=s[1],observed_score=score,
                                     at_application=list(old1),stale=stale,would_expire=withheld))
                assert found==original
    return dict(reviewed=len(rows),unscorable=missing,stale=sum(r['stale'] for r in rows),
                signalled=sum(r['would_expire'] for r in rows),
                missed=sum(r['stale'] and not r['would_expire'] for r in rows),
                withheld_on_road=sum(r['would_expire'] and r['at_application'][0]=='racing' for r in rows),
                withheld_unconfirmed=sum(r['would_expire'] and not r['stale'] for r in rows),receipts=rows)


def edge_cases():
    film=Film(PRIOR/'races/a/1-screenshot')
    r=next(x for x in steering_received_on_a_result_card(film) if x['first_arrow_on_menu'])
    n=r['applied'];a=film.jpeg(n-1);b=film.jpeg(n);old=film.jpeg(r['seen'])
    strip=[(n-1,a),(n,b)]
    assert finish_score(n,b,strip)==r['score']
    for broken in ([],[(n,b)],[(n-3,a),(n,b)],[(n-1,a),(n,old)],[(n-1,old),(n,b)],[(n-1,b'bad'),(n,b)]):
        assert finish_score(n,b,broken) is None
    steering_only=['sequence',{'steps':[{'keys':['ArrowRight'],'duration_frames':6}]}]
    assert should_expire(('racing',2),steering_only,0)
    assert not should_expire(('racing',None),steering_only,r['score'])
    assert not should_expire(('menu',1),steering_only,r['score'])
    for keys in ([],['Space'],['ArrowLeft','Space']):
        assert not should_expire(('racing',2),['sequence',{'steps':[{'keys':keys}]}],r['score'])
    assert not should_expire(('racing',2),['skip',{}],r['score'])


def figure():
    from io import BytesIO
    from PIL import Image
    records=load(HERE/'last-check.json')
    cases=load(HERE/'archived.json')['receipts']
    examples=[next(r for r in cases if r['stale'] and r['would_expire']),
              next(r for r in cases if r['stale'] and not r['would_expire'])]
    assert len(records)==6
    with Image.open(HERE/'last-check.png') as panel:
        for i,r in enumerate(examples):
            film=Film(PRIOR/'races'/r['course']/r['trial'])
            for j,key in enumerate(('source','grid','applied')):
                e=records[i*3+j];n=r[key]
                assert (e['course'],e['trial'],e['frame'],e['sha256'])==(r['course'],r['trial'],n,film.digest(n))
                x,y=e['xy']
                with Image.open(BytesIO(film.jpeg(n))) as original:
                    crop=original.crop((60,60,580,580)).resize((248,248),Image.Resampling.LANCZOS)
                assert panel.crop((x,y,x+248,y+248)).tobytes()==crop.tobytes()


if __name__=='__main__':
    edge_cases()
    figure()
    report=retrospective()
    assert report==load(HERE/'archived.json')
    print(json.dumps(dict(probe=probe(),**{k:v for k,v in report.items() if k!='receipts'}),indent=2))

"""Replay the complete public races, pictured peaks, first different control and the frozen scoring rule."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from statistics import median

from PIL import Image
from matched import COURSES, HERE, LANES, audit as paired_timing, load
from replay import Film, live_trace, reference_comparison, split_points, summarize_races
from road_pixels import measure, track_image
from race_score import read_race_score


def menu_frames(points):
    start=None
    previous=None
    for n,kind,_ in points:
        if kind=='menu' and previous=='racing':
            start=n
        if kind!='menu' and start is not None:
            yield min(start+2,n-1)
            start=None
        previous=kind
    if start is not None:
        yield min(start+2,points[-1][0])


def score(film):
    points=film.optical()
    hud=summarize_races(points)
    cards=load(film.folder/'printed.json')
    ends=[c for c in cards if c['kind']=='card']
    assert [c['frame'] for c in ends]==list(menu_frames(points))
    running=0
    hits=[]
    for item in cards:
        n=item['frame']
        raw=film.jpeg(n)
        assert sha256(raw).hexdigest()==item['hash'] and (film.folder/'pictures'/(item['hash']+'.jpg')).read_bytes()==raw
        text=' '.join(w['text'] for w in item['words'])
        with Image.open(BytesIO(raw)) as im:
            if item['kind']=='card':
                crop=im.crop((160,231,480,310)).resize((960,237),Image.Resampling.LANCZOS)
                value=int(re.search(r'\bScore\s*:\s*(\d+)\b',text,re.I)[1])
                high=int(re.search(r'\bHighscore\s*:\s*(\d+)\b',text,re.I)[1])
                running=max(running,value)
                assert (value,high)==(item['score'],item['high']) and running==high
                hits.append((value,'card',n,item['hash']))
            else:
                assert item['kind']=='hud' and points[n-1][1:]==('racing',item['optical_hud'])
                crop=im.crop((75,72,230,121)).resize((620,196),Image.Resampling.LANCZOS)
                hits.append((item['optical_hud'],'hud',n,item['hash']))
        assert sha256(crop.tobytes()).hexdigest()==item['crop_sha256']
    for digit,ocr in zip(hud['completed_scores'],ends,strict=True):
        assert digit is None or digit==ocr['score']
    candidates=[v for v in [*hud['completed_hud_peaks'],hud['ongoing_score']] if v is not None]
    reads=[c['optical_hud'] for c in cards if c['kind']=='hud']
    assert reads==([max(candidates)] if candidates else [])
    peak,kind,n,digest=max(hits,key=lambda h:(h[0],h[1]=='card',-h[2]))
    return dict(peak=peak,frame=n,source=kind,hash=digest,printed=[i['score'] for i in ends])


def choices(course,ref,first):
    folder=HERE/'races'/course
    branch=load(folder/'choice.json')
    if first is None:
        assert branch=={'frame':None}
        return None
    f=first['frame']
    assert f==branch['frame'] and branch['applied']==f+4
    runs={}
    data=load(HERE/'matched'/course/'decisions.json')
    for lane in LANES:
        film=Film(folder/('branch-'+lane))
        choice=next(r for r in data['turns'] if r['frame']==f and r['lane']==lane)
        result=film.result
        assert result['seed']==COURSES[course] and len(film.frames)==branch['through']==result['pictures']
        assert [r[3] for r in film.frames[:f+4]]==[r[3] for r in ref.frames[:f+4]]
        prefix={r['frame']:r for r in ref.decisions}
        for d in film.decisions:
            n=d['frame']; ack=d['receipt']
            assert ack.get('ok') and ack['frame']==n+4
            if n<f:
                assert d['action']==prefix[n]['action']
            elif n==f:
                assert d['photo']==first['photo']==choice['photo'] and d['action']==choice['action']
            else:
                assert d['action']==['skip',{}]
        assert len([d for d in film.decisions if d['frame']==f])==1
        runs[lane]=film
    delta=split_points(runs['screenshot'],runs['measurements'])
    observed={}
    for lane,film in runs.items():
        points=film.optical()
        on_menu=next((n for n,k,v in points if n>f and k=='menu'),None)
        final=film.jpeg(len(film.frames))
        observed[lane]=dict(first_menu=on_menu,final_hash=film.digest(len(film.frames)),
                            final_screen=points[-1][1],final_score=points[-1][2],final_car=measure(final).get('car'))
    return dict(frame=f,applied=f+4,through=branch['through'],answers=first['answers'],
                first_different_key_frame=delta['first_different_held_keys'],first_different_picture=delta['first_different_picture'],
                later_picture=delta['later_picture'],outcomes=observed)


def timing(rows):
    applied=[r for r in rows if r['applied']]
    def mid(key,items):
        return round(median(r[key] for r in items),3) if items else None
    return dict(returned=len(rows),valid=sum(r['valid'] for r in rows),applied=len(applied),
                missed_at_end=len(rows)-len(applied),valid_ready_by_deadline=sum(r['valid'] and r['ready']<=1500 for r in rows),
                valid_applied_by_game_deadline=sum(r['valid'] and r['game_ms']<=1500 for r in applied),
                median_return_ms=mid('ready',rows),median_applied_game_ms=mid('game_ms',applied),
                median_receipt_wall_ms=mid('ack_wall_ms',applied))


def audit_all():
    turns,services=set(),set()
    matched=paired_timing(turns,services)
    assert matched==load(HERE/'matched-results.json')
    order=[(c,n) for c in COURSES for n in ('1-screenshot','1-measurements','2-measurements','2-screenshot')]
    schedule=[json.loads(l) for l in (HERE/'schedule.jsonl').read_text().splitlines()]
    assert [(r['course'],r['trial']) for r in schedule]==[('a','matched'),('b','matched'),*order]
    assert all(r['returncode']==0 and r['start_ns']<r['end_ns'] for r in schedule)
    assert all(x['end_ns']<=y['start_ns'] for x,y in zip(schedule,schedule[1:]))
    refs={c:Film(HERE/'races'/c/'reference') for c in COURSES}
    courses={}
    times={lane:[] for lane in LANES}
    for c,seed in COURSES.items():
        ref=refs[c]
        assert len(ref.frames)==1200 and ref.result['seed']==seed
        bank=load(HERE/'matched'/c/'decisions.json')['bank']
        reference_decisions={r['frame']:r for r in ref.decisions}
        for b in bank:
            row=reference_decisions[b['frame']]
            assert b['sha256']==ref.digest(b['frame']) and b['held']==row['held']['keys'] and b['program']==row['program']
        trials={}; comparisons={}
        for i in (1,2):
            pair={}
            for lane in LANES:
                name=f'{i}-{lane}'
                film=Film(HERE/'races'/c/name)
                ts=live_trace(film,seed,lane,turns,services)
                times[lane].extend(ts)
                r=film.result
                # Both shared starts and the first model observation precede any model-chosen move.
                assert [f[3] for f in film.frames[:12]]==[f[3] for f in ref.frames[:12]]
                trials[name]=dict(score=score(film),timing=timing(ts),frames=len(film.frames),
                                  missing_rendered_frames=1200-len(film.frames),
                                  missed_input_windows=r['gateway']['skipped'],refused=r['gateway']['refused'],
                                  replaced=r['gateway']['replaced'],dropped=r['gateway']['dropped'])
                pair[lane]=film
            comparisons[str(i)]=split_points(pair[LANES[0]],pair[LANES[1]])
        sums={lane:sum(trials[f'{i}-{lane}']['score']['peak'] for i in (1,2)) for lane in LANES}
        courses[c]=dict(seed=seed,trials=trials,sums=sums,live_differences=comparisons,
                        matched_replay=choices(c,ref,matched['courses'][c]['first_different']))
    sums={lane:sum(r['sums'][lane] for r in courses.values()) for lane in LANES}
    more_hits=matched['lanes']['measurements']['within_1500ms']>matched['lanes']['screenshot']['within_1500ms']
    increases=sums['measurements']>sums['screenshot']
    preserves=all(v['sums']['measurements']>=v['sums']['screenshot'] for v in courses.values())
    assert len(services)==1
    return dict(courses=courses,reference_overlap=reference_comparison(refs['a'],refs['b']),sums=sums,
                live_timing={lane:timing(v) for lane,v in times.items()},more_deadline_hits=more_hits,
                greater_pooled_score=increases,neither_course_fell=preserves,passes_rule=more_hits and increases and preserves)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--same-picture',action='store_true',help='Verify the matching reference pictures and the first replayed moves.')
    args=parser.parse_args()
    if args.same_picture:
        paired=paired_timing()
        refs={c:Film(HERE/'races'/c/'reference') for c in COURSES}
        summary={'reference':reference_comparison(refs['a'],refs['b']),
                 'replays':{c:choices(c,ref,paired['courses'][c]['first_different']) for c,ref in refs.items()}}
        assert summary==load(HERE/'choice-results.json')
        print(json.dumps(summary,indent=2))
        raise SystemExit(0)
    computed=audit_all()
    assert computed==load(HERE/'results.json')
    print(json.dumps({k:v for k,v in computed.items() if k!='courses'},indent=2))

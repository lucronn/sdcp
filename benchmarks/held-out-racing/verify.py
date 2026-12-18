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
from replay import Film, live_trace, reference_comparison, split_points, summarize_races, steering_received_on_a_result_card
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


def score(film, confirm_missing_hud=None):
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
                numeric=[w['text'].strip() for w in item['words'] if w['text'].strip().isdigit()]
                if not numeric and confirm_missing_hud is not None:
                    assert confirm_missing_hud(film.folder,item),(film.folder,n)
                else:
                    assert str(item['optical_hud']) in numeric,(film.folder,n,text,item['optical_hud'])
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
        steps=choice['action'][1].get('steps',[])
        if choice['action'][0]=='sequence':
            held=[sorted(st['keys']) for st in steps for _ in range(st['duration_frames'])]
            for n in range(f+5,len(film.frames)+1):
                i=n-(f+5)
                assert sorted(film.frames[n-1][4])==(held[i] if i<len(held) else [])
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
    valid_applied=[r for r in applied if r['valid']]
    def mid(key,items):
        return round(median(r[key] for r in items),3) if items else None
    return dict(returned=len(rows),valid=sum(r['valid'] for r in rows),applied=len(applied),
                valid_applied=len(valid_applied),median_valid_applied_game_ms=mid('game_ms',valid_applied),
                missed_at_end=len(rows)-len(applied),valid_ready_by_deadline=sum(r['valid'] and r['ready']<=1500 for r in rows),
                valid_applied_by_game_deadline=sum(r['valid'] and r['game_ms']<=1500 for r in applied),
                median_return_ms=mid('ready',rows),median_applied_game_ms=mid('game_ms',applied),
                median_receipt_wall_ms=mid('ack_wall_ms',applied))


def stale_figure():
    folder=HERE/'stale'
    info=load(folder/'source.json')
    film=Film(HERE/'races'/info['course']/info['trial'])
    first=next(r for r in steering_received_on_a_result_card(film) if r['first_arrow_on_menu'])
    assert info['event']==first
    for file,field in [('seen','seen'),('accepted','applied'),('held','first_arrow_on_menu'),('resumed','racing_again')]:
        n=first[field]
        if n is not None:
            assert info['pictures'][file]=={'frame':n,'hash':film.digest(n)}
            assert (folder/(file+'.jpg')).read_bytes()==film.jpeg(n)
    with Image.open(folder/'comparison.png') as panel:
        for i,key in enumerate(('seen','accepted')):
            with Image.open(folder/(key+'.jpg')) as original:
                patch=original.crop((60,60,580,580)).resize((370,370),Image.Resampling.LANCZOS)
                x=22+443*i
                assert panel.crop((x,108,x+370,478)).tobytes()==patch.tobytes()
    return first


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
                                  steering_on_result_card=steering_received_on_a_result_card(film),
                                  missing_rendered_frames=1200-len(film.frames),
                                  decision_points=299,observations_delivered=len(film.decisions),
                                  unsampled_points=299-len(film.decisions),skip_replies=r['gateway']['skipped'],
                                  refused=r['gateway']['refused'],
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
    overlap=reference_comparison(refs['a'],refs['b'])
    assert load(HERE/'choice-results.json')==dict(reference=overlap,replays={c:r['matched_replay'] for c,r in courses.items()})
    return dict(courses=courses,reference_overlap=overlap,sums=sums,
                live_timing={lane:timing(v) for lane,v in times.items()},more_deadline_hits=more_hits,
                greater_pooled_score=increases,neither_course_fell=preserves,passes_rule=more_hits and increases and preserves)


def media(study):
    sources=load(HERE/'score-cards.json')
    assert [(r['course'],r['trial']) for r in sources]==[(c,f'{i}-{l}') for c in COURSES for i in (1,2) for l in LANES]
    with Image.open(HERE/'score-cards.png') as collage:
        for row in sources:
            sc=study['courses'][row['course']]['trials'][row['trial']]['score']
            assert (row['frame'],row['hash'],row['kind'])==(sc['frame'],sc['hash'],sc['source'])
            file=HERE/'races'/row['course']/row['trial']/'pictures'/(sc['hash']+'.jpg')
            with Image.open(file) as original:
                part=original.crop(row['box']);x,y=row['xy']
                assert part.tobytes()==collage.crop((x,y,x+part.width,y+part.height)).tobytes()
    clip=load(HERE/'clip.json')
    assert (clip['course'],clip['pair'],clip['first_frame'],clip['last_frame'])==('a',1,1,300)
    assert clip['stream']['nb_read_frames']=='400' and float(clip['stream']['duration'])==20
    for i,l in enumerate(LANES):
        film=Film(HERE/'races/a'/('1-'+l))
        assert [film.digest(n) for n in (1,300)]==[clip['source_openings'][i],clip['source_endings'][i]]
    for base,digest in clip['files'].items():
        assert sha256((HERE.parents[1]/'media'/base).read_bytes()).hexdigest()==digest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--same-picture',action='store_true',help='Verify the matching reference pictures and the first replayed moves.')
    parser.add_argument('--first-late-steer',action='store_true',help='Verify the original pictures of a move arriving on the result screen.')
    args=parser.parse_args()
    if args.first_late_steer:
        print(stale_figure())
        raise SystemExit(0)
    if args.same_picture:
        paired=paired_timing()
        refs={c:Film(HERE/'races'/c/'reference') for c in COURSES}
        summary={'reference':reference_comparison(refs['a'],refs['b']),
                 'replays':{c:choices(c,ref,paired['courses'][c]['first_different']) for c,ref in refs.items()}}
        assert summary==load(HERE/'choice-results.json')
        print(json.dumps(summary,indent=2))
        raise SystemExit(0)
    stale_figure()
    computed=audit_all()
    assert computed==load(HERE/'results.json')
    media(computed)
    print(json.dumps({k:v for k,v in computed.items() if k!='courses'},indent=2))

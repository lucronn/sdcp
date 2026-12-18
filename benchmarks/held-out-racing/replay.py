"""Read each original delivered JPEG and verify the timed controls and their physical application."""
from functools import lru_cache
import gzip
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

from matched import HERE, LANES, check_warmup, load, validate_decision
from road_pixels import measure, track_image
sys.path.insert(0,str(HERE.parent/'four-games'))
from race_score import read_race_score, summarize_races


def compressed_lines(path):
    with gzip.open(path,'rt') as stream:
        return [json.loads(line) for line in stream]


class Film:
    def __init__(self,folder):
        self.folder=folder
        self.result=load(folder/'result.json')
        self.frames=compressed_lines(folder/'frames.jsonl.gz')
        self.decisions=compressed_lines(folder/'decisions.jsonl.gz')
        self.raw=lzma.decompress((folder/'frames.mjpg.xz').read_bytes())
        assert [r[0] for r in self.frames]==list(range(1,len(self.frames)+1))
        offset=0
        for n,start,size,digest,held in self.frames:
            assert start==offset and sha256(self.raw[start:start+size]).hexdigest()==digest
            offset+=size
        assert offset==len(self.raw)
        for row in self.decisions:
            assert row['photo']==self.frames[row['frame']-1][3]

    def jpeg(self,frame):
        _,start,size,_,_=self.frames[frame-1]
        return self.raw[start:start+size]

    def digest(self,frame):
        return self.frames[frame-1][3]

    def optical(self):
        decoded={}
        points=[]
        for n,_,_,digest,_ in self.frames:
            if digest not in decoded:
                decoded[digest]=read_race_score(track_image(self.jpeg(n)))
            points.append((n,*decoded[digest]))
        return points


def keys_after_application(film):
    changes={r['receipt']['frame']+1:r for r in film.decisions if r['receipt'].get('ok') and r['action'][0]!='skip'}
    expected=[]
    start=0
    for n,_,_,_,held in film.frames:
        if n in changes:
            row=changes[n]
            start=n
            tool,params=row['action']
            if row.get('shared_start'):
                assert [tool,params]==['press_key',{'key':'Space'}]
                expected=[['Space'],['Space']]
            else:
                assert tool=='sequence'
                expected=[sorted(s['keys']) for s in params['steps'] for _ in range(s['duration_frames'])]
        i=n-start
        assert sorted(held)==(expected[i] if i<len(expected) else []),(film.folder,n)


def live_trace(film,seed,lane,turns,services):
    r=film.result
    assert r['seed']==seed and r['frames']==len(film.frames)==1200 and r['game_s']==60
    assert r['driver']==lane and r['condition']=='realtime' and r['render']['wall_capped_s'] is None
    assert not r['render']['input_timeouts'] and not r['render']['hangs']
    assert [s['frame'] for s in film.decisions[:2]]==[4,8] and all(s.get('shared_start') for s in film.decisions[:2])
    check_warmup(load(film.folder/'warmup.json'),turns,services)
    previous=0
    timing=[]
    for row in film.decisions:
        f=row['frame'];ack=row['receipt']
        assert previous<f<1200 and f%4==0
        previous=f
        assert row['seen_ns']<=row['ready_ns']<=row['receipt_ns']
        applied=ack.get('ok') is True
        if applied:
            assert not ack.get('error') and ack['tool']==row['action'][0]
            assert f<ack['frame']<=1200 and ack['frame']%4==0
            assert f<=ack['run_frame']<=ack['received_frame']<=ack['frame']
        if row.get('shared_start'):
            assert applied and row['action']==['press_key',{'key':'Space'}]
            continue
        ready,valid=validate_decision(row,film.jpeg(f),lane,turns,services,row['held']['keys'],row['program'],True)
        if not applied:
            assert row is film.decisions[-1] and (ack.get('missed_end') or ack.get('error')=='episode is stopped')
        timing.append(dict(valid=valid,ready=ready,applied=applied,
                           ack_wall_ms=(row['receipt_ns']-row['seen_ns'])/1e6 if applied else None,
                           game_ms=(ack['frame']-f)*50 if applied else None))
    keys_after_application(film)
    return timing


def reference_comparison(a,b):
    def same_shape(first,second):
        return tuple(first.get(k)==second.get(k) for k in ('car','stripe','orange','blue','upper_blue_letters'))
    differences=0
    shape_differences=[0]*5
    first=None
    for n in range(1,1201):
        if a.digest(n)==b.digest(n):
            continue
        differences+=1
        if first is None:
            first=n
        equal=same_shape(measure(a.jpeg(n)),measure(b.jpeg(n)))
        for i,m in enumerate(equal):
            shape_differences[i]+=int(not m)
    return dict(frames=1200,identical=1200-differences,first_different=first,
                changed_measurements=dict(zip(('car','stripe','orange','blue','upper_blue_letters'),shape_differences)))


def split_points(left,right):
    assert [r[0] for r in left.frames]==[r[0] for r in right.frames]
    keys=next((a[0] for a,b in zip(left.frames,right.frames) if sorted(a[4])!=sorted(b[4])),None)
    image=next((a[0] for a,b in zip(left.frames,right.frames) if a[3]!=b[3]),None)
    common=None
    by={r['frame']:r for r in right.decisions}
    for r in left.decisions:
        other=by.get(r['frame'])
        if other and other['photo']==r['photo'] and other['action']!=r['action']:
            common=dict(frame=r['frame'],photo=r['photo'],screenshot=r.get('raw_action'),
                        measurements=other.get('raw_action'),screenshot_applied=r['receipt'].get('frame'),
                        measurements_applied=other['receipt'].get('frame'))
            break
    excerpt=None
    if image:
        n=min(image+20,len(left.frames))
        def picture(f):
            j=f.jpeg(n)
            return dict(hash=f.digest(n),car=measure(j).get('car'),score=read_race_score(track_image(j))[1])
        excerpt=dict(frame=n,screenshot=picture(left),measurements=picture(right))
    return dict(first_different_held_keys=keys,first_different_picture=image,first_different_on_common_picture=common,
                later_picture=excerpt)


def steering_received_on_a_result_card(film):
    """Find steering from a racing picture that reached two pictured result-card frames."""
    events=[]
    for i,row in enumerate(film.decisions):
        ack=row['receipt']
        if row.get('shared_start') or row.get('format_error') or row['action'][0]!='sequence' or not ack.get('ok'):
            continue
        keys={key for step in row['action'][1]['steps'] for key in step['keys']}
        if 'Space' in keys or not any(k.startswith('Arrow') for k in keys):
            continue
        end=ack['frame']
        if end>=len(film.frames):
            continue
        start_screen,_=read_race_score(track_image(film.jpeg(row['frame'])))
        end_screen,points=read_race_score(track_image(film.jpeg(end)))
        next_screen,next_points=read_race_score(track_image(film.jpeg(end+1)))
        if start_screen!='racing' or end_screen!='menu' or next_screen!='menu' or points is None or next_points!=points:
            continue
        stopped=len(film.frames)
        for other in film.decisions[i+1:]:
            if other['receipt'].get('ok') and other['action'][0]!='skip':
                stopped=other['receipt']['frame']
                break
        first_held=next((f for f in range(end+1,stopped+1)
                         if any(k.startswith('Arrow') for k in film.frames[f-1][4])
                         and read_race_score(track_image(film.jpeg(f)))[0]=='menu'),None)
        resumed=next((f for f in range(end+2,len(film.frames)+1)
                      if read_race_score(track_image(film.jpeg(f)))[0]=='racing'),None)
        events.append(dict(seen=row['frame'],applied=end,score=points,first_arrow_on_menu=first_held,
                           racing_again=resumed,decision_picture=row['photo'],application_picture=film.digest(end)))
    return events

"""Evaluate original frame pairs and separately count packets whose strip was actually recorded."""
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import sys

from restart import HERE, confirms, inspect_picture
from live import Film, finish_labels, load, packet
from verify import score
from hud import confirm as hud_confirm

PRIOR=HERE.parent/'race-reply-window'
OLDER=HERE.parent/'held-out-racing'


def census(film,with_strips):
    points=film.optical()
    # The independent recorder and Vision OCR supply the labels and sampled score pictures.
    score(film,confirm_missing_hud=hud_confirm)
    labels=finish_labels(film,points)
    intervals=[]
    states={}
    last=None
    for kind,group in groupby(points,key=lambda r:r[1]):
        span=list(group)
        start,end=span[0][0],span[-1][0]
        if kind=='menu' and last=='racing':
            ref=next((labels[n] for n in range(start,end+1) if n in labels),None)
            intervals.append(dict(first=start,last=end,score=ref,earliest_pair=None,delivered_pair=None,at_recorded_observation=None))
        for n,_,_ in span:
            states[n]='road' if kind=='racing' else 'finish' if n in labels else 'opening' if last is None and kind=='menu' else 'unknown'
        last=kind
    cache={}
    def value(n):
        h=film.digest(n)
        if h not in cache:
            cache[h]=inspect_picture(film.jpeg(n))
        return cache[h]
    def scanner(numbers,packets):
        seen_road=False
        cases=Counter()
        for n in numbers:
            v=value(n)
            if v[0]=='road':
                seen_road=True
            eligible=(n>1 and seen_road and v[0]=='scoreboard' and value(n-1)==v)
            if packets is not None and with_strips:
                row=packets[n]
                strip=row['strip']
                assert row['photo']==film.digest(n) and all(film.digest(f)==h for f,h in strip)
                eligible=eligible and [f for f,_ in strip[-2:]]==[n-1,n]
            truth=states[n]
            cases[truth]+=1
            if eligible:
                cases['positive_'+truth]+=1
                interval=next((r for r in intervals if r['first']<=n<=r['last']),None)
                if interval:
                    column='earliest_pair' if packets is None else 'delivered_pair' if with_strips else 'at_recorded_observation'
                    if interval[column] is None:
                        interval[column]=n
        return dict(sorted(cases.items()))
    frame_counts=scanner(range(1,len(film.frames)+1),None)
    packets={r['frame']:r for r in film.decisions}
    callback_counts=scanner(sorted(packets),packets)
    return dict(frames=frame_counts,callbacks=callback_counts,strip_recorded=with_strips,finishes=intervals)


def archive():
    result={}
    for c in ('a','b'):
        for name in ('1-screenshot','1-measurements','2-screenshot','2-measurements'):
            result['original/'+c+'/'+name]=census(Film(OLDER/'races'/c/name),False)
        for name in ('forward','guard'):
            result['polling/'+c+'/'+name]=census(Film(PRIOR/'races'/c/name),True)
    full=Counter();actual=Counter();inferred=Counter()
    for r in result.values():
        full.update(r['frames'])
        (actual if r['strip_recorded'] else inferred).update(r['callbacks'])
    rows=[r for run in result.values() for r in run['finishes']]
    delivered=[r for run in result.values() if run['strip_recorded'] for r in run['finishes']]
    return dict(races=result,frames=dict(full),delivered_packets=dict(actual),reconstructed_packets=dict(inferred),
                finishes=len(rows),seen_in_frames=sum(r['earliest_pair'] is not None for r in rows),
                finishes_with_strip_records=len(delivered),seen_in_delivered_packets=sum(r['delivered_pair'] is not None for r in delivered))


if __name__=='__main__':
    r=archive()
    assert r==load(HERE/'archive-results.json')
    print(json.dumps({k:v for k,v in r.items() if k!='races'},indent=2))

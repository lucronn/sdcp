"""Re-select previously unseen live driving situations without reading their replies, scores or latencies."""
from hashlib import sha256
import json

from matched import COURSES, HERE, audit, load
from replay import Film
from road_pixels import measure


def verify():
    prior={sha256(p.read_bytes()).hexdigest() for p in (HERE.parent/'frames').glob('*.jpg')}
    for course in COURSES:
        prior.update(r['sha256'] for r in load(HERE/'matched'/course/'decisions.json')['bank'])
    missing={}
    for course,source in [('a','1-screenshot'),('b','1-measurements')]:
        raw=Film(HERE/'races'/course/source)
        selected={}
        for r in raw.decisions:
            f=r['frame'];w=(f-1)//100
            if r.get('shared_start') or w in selected or raw.digest(f) in prior:
                continue
            if not measure(raw.jpeg(f)).get('car'):
                continue
            selected[w]=dict(frame=f,window=w,sha256=raw.digest(f),held=r['held']['keys'],program=r['program'],source=source)
            prior.add(raw.digest(f))
            assert raw.jpeg(f)==(HERE/'fresh'/course/f'{f}.jpg').read_bytes()
        assert list(selected.values())==load(HERE/'fresh'/course/'decisions.json')['bank']
        missing[course]=sorted(set(range(12))-set(selected))
    t,s=set(),set()
    audit(t,s)
    result=audit(t,s,kind='fresh')
    assert result['unique_pictures']==sum(12-len(m) for m in missing.values()) and result['seen_in_earlier_study']==0
    assert result==load(HERE/'fresh-results.json')
    return result,missing


if __name__=='__main__':
    result,missing=verify()
    print(json.dumps(dict(timing=result['lanes'],missing_windows=missing),indent=2))

"""Locate the longest uninterrupted run of the same readable positive HUD score."""
from itertools import groupby
import json
from archive_check import Film, HERE, load


def longest(film):
    points=film.optical()
    spans=[]
    for (kind,v),group in groupby(points,key=lambda r:(r[1],r[2])):
        rows=list(group)
        if kind!='racing' or v is None or v<=0:
            continue
        first,last=rows[0][0],rows[-1][0]
        spans.append((last-first,first,last,v))
    if not spans:
        return None
    length,first,last,value=min(spans,key=lambda s:(-s[0],s[1]))
    moves=[r['frame'] for r in film.decisions if first<=r['frame']<=last]
    return dict(first=first,last=last,elapsed_ms=length*50,score=value,
                source_hashes=[film.digest(first),film.digest(last)],callbacks=moves,
                distinct_pictures=len({film.digest(n) for n in range(first,last+1)}))


def report():
    return {c:longest(Film(HERE/'races'/c/'offline')) for c in ('a','b')}

if __name__=='__main__':
    r=report()
    assert r==load(HERE/'notebook-plateaus.json')
    print(json.dumps(r,indent=2))

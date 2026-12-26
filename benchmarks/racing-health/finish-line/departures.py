"""Count separate off-stripe intervals in a restored previous-player race."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import json
import sys

from compare import HERE,ledgers,read


def count(root,case):
    sys.path[:0]=[str(root/"release"),str(root/"kit")]
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    game=root/(case+"-release")
    assert read(game/"practice.json")["notebook_sha256"]==read(HERE/"builds.json")["release"]["notebook"]
    frames=ledgers(game)[0]

    @lru_cache(maxsize=48)
    def stripe(key):
        photo=(game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(photo).hexdigest()==key
        board=track_image(photo)
        return read_racing_line(board) if read_race_score(board)[0]=="racing" else None

    hist=Counter()
    longest=None
    for color,group in groupby(sorted(frames),key=lambda tick:stripe(frames[tick])):
        if color!="purple":continue
        ticks=list(group)
        size=len(ticks)
        first,last=ticks[0],ticks[-1]
        assert last-first+1==size
        hist[size]+=1
        if longest is None or size>longest["frames"]:
            longest=dict(start=first,end=last,frames=size,first_picture=frames[first],last_picture=frames[last])
    total=sum(size*n for size,n in hist.items())
    assert total==read(HERE/"ubuntu.json")[case]["roles"]["release"]["colors"]["purple"]
    return dict(intervals=sum(hist.values()),purple_frames=total,length_frequencies={str(k):hist[k] for k in sorted(hist)},longest=longest)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("root",type=lambda path:Path(path).resolve())
    p.add_argument("case",choices=("fresh-a","fresh-b","fresh-c","fresh-d"))
    a=p.parse_args()
    result=count(a.root,a.case)
    if result!=read(HERE/"departures.json")[a.case]:raise ValueError("Restored stripe intervals differ")
    print(json.dumps(result,indent=2))

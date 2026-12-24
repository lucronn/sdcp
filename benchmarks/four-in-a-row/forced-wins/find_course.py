"""Select the first reachable disagreement, independent of either branch's final score."""
from pathlib import Path
from functools import lru_cache
from itertools import product
import json
import sys
from grade import load_strategy,HERE


def scan(release,trial):
    pins=json.loads((HERE/'players.json').read_bytes())
    old=load_strategy(release,pins['released_strategy'],'release')
    new=load_strategy(trial,pins['trial_strategy'],'trial')
    baseline=lru_cache(None)(old.choose_column)
    challenger=lru_cache(None)(new.choose_column)
    for number,(one,two) in enumerate(product(range(7),repeat=2),1):
        mine=theirs=0
        replies=[]
        disagreement=None
        for turn in range(21):
            moves=dict(old.legal_drops(mine|theirs))
            if not moves: break
            col=baseline(mine,theirs)
            if disagreement is None and (mine|theirs).bit_count()>=18:
                alt=challenger(mine,theirs)
                if col!=alt:
                    disagreement=dict(drop=turn+1,release=col,trial=alt)
            mine |= moves[col]
            if old.won(mine):break
            moves=dict(old.legal_drops(mine|theirs))
            if not moves:break
            opponent=(one,two)[turn] if turn<2 else baseline(theirs,mine)
            if opponent not in moves:raise ValueError('Illegal opening')
            theirs |= moves[opponent]
            replies.append(opponent)
            if old.won(theirs):break
        if disagreement:
            return dict(checked=number,opening=[one,two],replies=replies,difference=disagreement)
    return dict(checked=49,opening=None,replies=None,difference=None)


if __name__=='__main__':
    a,b,out=map(Path,sys.argv[1:]);result=scan(a,b)
    out.write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

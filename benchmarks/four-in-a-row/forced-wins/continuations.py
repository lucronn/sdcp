"""Independently score legal replies on a 42-square row-major board."""
from functools import lru_cache
import json
from pathlib import Path
import sys

LINES = tuple(tuple((y+k*dy)*7+x+k*dx for k in range(4))
              for x in range(7) for y in range(6) for dx,dy in ((0,1),(1,0),(1,1),(-1,1))
              if 0<=x+3*dx<7 and 0<=y+3*dy<6)
assert len(LINES)==69
THROUGH = tuple([line for line in LINES if i in line] for i in range(42))


def validate(cases, report):
    examples=[]
    for i,case in enumerate(cases['cases']):
        board=''.join(col[y] if y<len(col) else '.' for y in range(6) for col in case['board'])
        def choices(b):
            return [next(i for i in range(c,42,7) if b[i]=='.') for c in range(7) if b[35+c]=='.']

        def after(b,p,side):
            shape=b[:p]+side+b[p+1:]
            if any(all(shape[i]==side for i in line) for line in THROUGH[p]):
                return 1,(p%7,)
            if '.' not in shape:
                return 0,(p%7,)
            value,tail=best(shape,'O' if side=='X' else 'X')
            return -value,(p%7,)+tail

        @lru_cache(maxsize=None)
        def best(b,side):
            replies=(after(b,p,side) for p in choices(b))
            return max(replies,key=lambda pair:(pair[0],-len(pair[1])*pair[0]))

        values={p%7:after(board,p,'X') for p in choices(board)}
        assert {c:v for c,(v,_) in values.items()}=={int(k):v for k,v in case['scores'].items()}
        row=report['rows'][i]
        if row['released']['value']!=row['trial']['value']:
            branches={}
            for role in ('released','trial'):
                column=row[role]['column']
                value,variation=values[column]
                assert value==row[role]['value']
                branches[role]=dict(outcome=value,plies=len(variation),columns=list(variation))
            examples.append(dict(index=i,board=case['board'],branches=branches))
        best.cache_clear()
    return dict(verified_positions=len(cases['cases']),examples=examples)


if __name__=='__main__':
    cases,report,out=map(Path,sys.argv[1:])
    out.write_text(json.dumps(validate(json.loads(cases.read_bytes()),json.loads(report.read_bytes())),indent=2)+'\n')

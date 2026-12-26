"""Count legal moves on fixed random numbered layouts, without a renderer or clock."""
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import median
import sys
from time import process_time_ns
from measure import HERE,expected_line,read,save


def reachable(board,side):
    inversions=sum(a>b for i,a in enumerate(board) if a for b in board[i+1:] if b)
    return (inversions if side%2 else inversions+side-1-board.index(0)//side)%2==0


def compare(package,sdk,out):
    source=package/"installed"
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==read(HERE/"builds.json")["trial"]["agent"]
    sys.path[:0]=[str(source),str(sdk)]
    from agent import ordered_route,plan_line_clicks
    rng=Random(2026122601)
    rows=[]
    for side in (3,4):
        goal=[*range(1,side**2),0]
        seen=set()
        while len(seen)<32:
            board=goal.copy()
            rng.shuffle(board)
            if not reachable(board,side):
                a,b=board.index(1),board.index(2)
                board[a],board[b]=board[b],board[a]
            if tuple(board) in seen or board==goal:
                continue
            seen.add(tuple(board))
            adjacent=ordered_route(tuple(board),side)
            state=board[:]
            compressed=[]
            last=None
            for cell in adjacent:
                delta=cell-state.index(0)
                state,length=expected_line(state,cell,side)
                assert length==1
                if delta==last:
                    compressed[-1]=cell
                else:
                    compressed.append(cell)
                last=delta
            assert state==goal
            state=board[:]
            for cell in compressed:
                state,_=expected_line(state,cell,side)
            assert state==goal
            state=board[:]
            path=compressed[:]
            actual=[]
            worst=0
            while path:
                start=process_time_ns()
                improved=plan_line_clicks(tuple(state),side,path)
                worst=max(worst,process_time_ns()-start)
                assert 0<len(improved)<=len(path)
                cell,*path=improved
                state,_=expected_line(state,cell,side)
                actual.append(cell)
            assert state==goal and len(actual)<=len(compressed)
            rows.append(dict(side=side,board=board,adjacent=len(adjacent),combined=len(compressed),
                             searched=len(actual),max_search_cpu_ms=round(worst/1e6,3)))
    summary={}
    for side in (3,4):
        group=[r for r in rows if r["side"]==side]
        summary[str(side)]=dict(boards=len(group),improved=sum(r["searched"]<r["combined"] for r in group),
                                equal=sum(r["searched"]==r["combined"] for r in group),
                                median={k:median(r[k] for r in group) for k in ("adjacent","combined","searched")},
                                total={k:sum(r[k] for r in group) for k in ("adjacent","combined","searched")})
    save(out,dict(seed=2026122601,summary=summary,boards=rows))
    print(summary)

if __name__=="__main__":
    compare(*(Path(s).resolve() for s in sys.argv[1:]))

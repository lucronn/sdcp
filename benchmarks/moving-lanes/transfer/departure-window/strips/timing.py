"""Measure the cost of rechecking the same recorded, obscured strip in memory."""
from pathlib import Path
import json
import platform
from statistics import median
import sys
from time import thread_time_ns

from measure import band, camera, sample
from reader import recover


def measure(game):
    frames = list(camera(game,set(range(1132,1149,4))))
    tick,key,board = frames[-1]
    assert tick==1148 and len(frames)==5
    def read():
        current = sample(board,board.row,tick/20)
        history = [sample(b,board.row,t/20) for t,_,b in frames[:-1]]
        mask = band(0,board.width) & ~current.visible
        return recover(current.hide(mask),history,mask,round(board.pitch*1.5))
    expected = read()
    assert expected[0].bit_count()==16 and expected[1]==0
    for _ in range(5):
        assert read()==expected
    samples=[]
    for _ in range(200):
        t=thread_time_ns()
        answer=read()
        samples.append(thread_time_ns()-t)
        assert answer==expected
    return dict(jpeg=key,platform=platform.platform(),python=platform.python_version(),
                timed_calls=len(samples),median_ms=median(samples)/1e6,
                p95_ms=sorted(samples)[189]/1e6,thread_ns=samples)


if __name__=='__main__':
    source,game,output = (Path(value).resolve() for value in sys.argv[1:])
    sys.path.insert(0,str(source))
    output.write_text(json.dumps(measure(game),indent=2)+'\n')

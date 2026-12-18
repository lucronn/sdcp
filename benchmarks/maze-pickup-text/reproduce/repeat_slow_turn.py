"""Repeat the normal dated opening with the existing participant clocks and selective original pictures."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


def repeat(project, directory, digest):
    official=project/'official'
    sys.path[:0]=[str(project),str(official)]
    import practice_notebook as practice
    os.environ.update(SDCP_MAZE_PROJECT=str(project),SDCP_MAZE_OFFICIAL=str(official))
    clock=Path(__file__).with_name('serve_stages.py')
    if not clock.is_file():
        clock=Path(__file__).resolve().parents[2]/'decision-timing/live-maze-reader/serve_stages.py'
    practice.__file__=str(clock)
    previous=practice.Observations.record
    saved_slow=0
    last=None
    def record(self,log,packet,reply,elapsed):
        nonlocal saved_slow,last
        previous(self,log,packet,reply,elapsed)
        jpeg=packet['image']
        key=sha256(jpeg).hexdigest()
        f=packet['frame']
        if key==digest or f==272 or (elapsed>=145 and saved_slow<8):
            if elapsed>=145:saved_slow+=1
            dest=directory/'timed-pictures'
            dest.mkdir(exist_ok=True)
            for image_key,raw in ([last] if last else [])+[(key,jpeg)]:
                file=dest/(image_key+'.jpg')
                if not file.exists():file.write_bytes(raw)
            with (directory/'retained.jsonl').open('a') as stamps:
                stamps.write(json.dumps(dict(frame=f,sha256=key,previous_picture=last[0] if last else None,
                                             relay_ms=round(elapsed,3),exact_target=key==digest))+'\n')
        last=key,jpeg
    practice.Observations.record=record
    options=Namespace(notebook=project/'runs/verified-notebooks/current.ipynb',output=directory,
                      games='blarglike',minutes=1/3,practice_date=date(2026,3,11),hash_frames=True,
                      profile_decisions=True,cave_digs=False,maze_motion=True,reuse_tool_catalog=False)
    practice.practice(options,official)


if __name__=='__main__':
    repeat(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])

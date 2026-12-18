"""Diagnostic replay that waits at the pictured pickup, leaving the selected notebook unchanged."""
from argparse import Namespace
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys


def serve():
    project=Path(os.environ['MAZE_ORACLE_PROJECT'])
    sys.path[:0]=[str(project),os.environ['MAZE_ORACLE_OFFICIAL']]
    from kaggle_evaluation.gga import gga_inference_server as server
    from gga.protocol import Action
    load=server._load_agent
    with Path('oracle-actions.jsonl').open('x',buffering=1) as record:
        def participant(*args,**kwargs):
            agent=load(*args,**kwargs)
            policy=agent.step
            until=None
            def step(obs,tools):
                nonlocal until
                action=policy(obs,tools)
                if obs.frame==1632 and sha256(obs.image).hexdigest()==os.environ['MAZE_ORACLE_IMAGE']:
                    until=obs.frame+48
                if until is not None and obs.frame<=until:
                    record.write(json.dumps(dict(frame=obs.frame,original=[action.tool,action.params],sent=['skip',{}]))+'\n')
                    return Action('skip',{})
                return action
            agent.step=step
            return agent
        server._load_agent=participant
        runpy.run_path(str(project/'practice_notebook.py'),run_name='__main__')


def play(project,official,output,reference):
    sys.path[:0]=[str(project),str(official)]
    import practice_notebook as practice
    turns=[json.loads(s) for s in (reference/'turns.jsonl').read_bytes().splitlines()]
    target=next(r for r in turns if r['frame']==1632)
    os.environ.update(MAZE_ORACLE_PROJECT=str(project),MAZE_ORACLE_OFFICIAL=str(official),MAZE_ORACLE_IMAGE=target['image_sha256'])
    practice.__file__=str(Path(__file__).resolve())
    normal=practice.Observations.record
    def record(self,log,packet,reply,elapsed):
        normal(self,log,packet,reply,elapsed)
        if 1600<=packet['frame']<=1684:
            jpeg=packet['image']; folder=output/'oracle-pictures'
            folder.mkdir(exist_ok=True)
            path=folder/(sha256(jpeg).hexdigest()+'.jpg')
            if not path.exists():path.write_bytes(jpeg)
    practice.Observations.record=record
    opts=Namespace(notebook=project/'runs/verified-notebooks/current.ipynb',output=output,games='blarglike',
                   minutes=1.45,practice_date=date(2026,3,12),hash_frames=True,profile_decisions=True,
                   maze_motion=True,cave_digs=False,reuse_tool_catalog=False)
    practice.practice(opts,official)


if __name__=='__main__':
    if sys.argv[1].startswith('--serve'):
        serve()
    else:
        play(*map(Path,sys.argv[1:]))

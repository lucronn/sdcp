"""Replay the selected maze navigator on just the public fields in the five opening receipts."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import time


class Recorded:
    def __getattr__(self,name):
        # A missing field must also fail callers that use getattr with a default.
        raise KeyError('The game receipt does not supply '+name)

class RecordedInfo(dict):
    def get(self,name,*default):
        return self[name]


def worker(project,official,pictures,circuit,fields):
    sys.path[:0]=[str(project),str(official)]
    import agent
    import gga.protocol
    data=json.loads(gzip.decompress(circuit.read_bytes()))
    assert data['agent']==sha256((project/'agent.py').read_bytes()).hexdigest()
    turns=data['games']['blarglike']['turns']
    recorded=json.loads(fields.read_text())
    navigator=agent.DungeonNavigator()
    original=agent.dungeon_scene
    scene_cpu=0

    def timed(*args,**kwargs):
        nonlocal scene_cpu
        start=time.thread_time_ns()
        try:return original(*args,**kwargs)
        finally:scene_cpu+=time.thread_time_ns()-start

    agent.dungeon_scene=timed
    rows=[]
    with tarfile.open(pictures) as bundle:
        for turn,metadata in zip(turns[:5],recorded,strict=True):
            obs=Recorded()
            obs.image=bundle.extractfile(str(turn['frame'])+'.jpg').read()
            assert sha256(obs.image).hexdigest()==turn['sha256']
            obs.elapsed_s,obs.frame,obs.last_action=turn['seconds'],turn['frame'],turn['previous']
            assert (metadata['frame'],metadata['seconds'],metadata['image_sha256'],metadata['previous'])==(
                obs.frame,obs.elapsed_s,turn['sha256'],obs.last_action)
            obs.info=RecordedInfo(grid_frames=metadata['grid_frames'])
            scene_cpu=0
            start=time.thread_time_ns()
            result=navigator.step(obs)
            elapsed=time.thread_time_ns()-start
            assert [result.tool,result.params]==turn['action'] and 0<scene_cpu<=elapsed
            rows.append(dict(frame=obs.frame,action=turn['action'],image=turn['sha256'],
                             navigator_cpu_ns=elapsed,scene_cpu_ns=scene_cpu,remainder_cpu_ns=elapsed-scene_cpu))
    return rows


if __name__=='__main__':
    if sys.argv[1]=='worker':
        print(json.dumps(worker(*map(Path,sys.argv[2:]))))
    else:
        *inputs,out=sys.argv[1:]
        runs=[json.loads(subprocess.check_output([sys.executable,__file__,'worker',*inputs],text=True))
              for _ in range(5)]
        Path(out).write_text(json.dumps(runs,indent=2)+'\n')
        print('Fifth picture, navigator CPU ms:',[round(r[-1]['navigator_cpu_ns']/1e6,3) for r in runs])

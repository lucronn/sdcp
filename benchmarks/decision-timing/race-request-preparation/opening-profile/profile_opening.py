"""Read the five retained maze JPEGs with a fresh copy of the selected scene reader."""
from functools import wraps
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import time


def worker(project,pictures,instrument):
    sys.path.insert(0,str(project))
    import agent
    import jpeg_rows
    stages={}
    def wrap(obj,method):
        original=getattr(obj,method)
        @wraps(original)
        def timed(*args,**kwargs):
            start=time.thread_time_ns()
            try:return original(*args,**kwargs)
            finally:stages[method]=stages.get(method,0)+time.thread_time_ns()-start
        setattr(obj,method,timed)
    if instrument:
        wrap(jpeg_rows,'read_rgb_source')
        for name in ('normalize','read_tiles','read_hud'):
            wrap(agent.DungeonReadings,name)
    reader=agent.DungeonReadings()
    rows=[]
    with tarfile.open(pictures) as bundle:
        for f in range(4,21,4):
            jpeg=bundle.extractfile(str(f)+'.jpg').read()
            stages.clear()
            start=time.thread_time_ns()
            cells,hud=agent.dungeon_scene(jpeg,reader)
            cpu=time.thread_time_ns()-start
            assert reader.native_frame is not None and len(cells)==600 and sum(stages.values())<=cpu
            rows.append(dict(frame=f,image=sha256(jpeg).hexdigest(),cpu_ns=cpu,
                             cells=sha256(''.join(cells).encode()).hexdigest(),hud=hud,stages=dict(stages)))
    return dict(source=sha256((project/'agent.py').read_bytes()).hexdigest(),rows=rows)

if __name__=='__main__':
    if sys.argv[1]=='worker':
        print(json.dumps(worker(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4]=='timed')))
    else:
        project,pictures,output=map(Path,sys.argv[1:])
        runs=[]
        for mode in ('plain','timed','timed','timed','timed','timed'):
            args=[sys.executable,__file__,'worker',str(project),str(pictures),mode]
            run=json.loads(subprocess.check_output(args,text=True))
            runs.append(run)
        for r in runs[1:]:
            assert r['source']==runs[0]['source']
            for a,b in zip(r['rows'],runs[0]['rows'],strict=True):
                assert all(a[key]==b[key] for key in ('frame','image','cells','hud'))
        output.write_text(json.dumps(runs,indent=2)+'\n')
        print('fifth-picture CPU ms',[round(r['rows'][4]['cpu_ns']/1e6,3) for r in runs])

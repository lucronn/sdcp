"""Time full participant decisions and compare every reconstructed period on recorded courses."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import thread_time_ns

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'multiple-frogs'))
from replay import replay

COURSES=('may','july','august')


def digest(data):
    return sha256(data).hexdigest()


def worker(source,kit,camera,audit):
    sys.path[:0]=[str(source),str(kit)]
    import moving_lanes
    import numpy as np
    from PIL import __version__ as pillow
    times=[]
    periods=[]
    period_ns=0
    if audit:
        original=moving_lanes.TrafficHistory.repeated
        def timed(self,row,turn):
            nonlocal period_ns
            start=thread_time_ns()
            result=original(self,row,turn)
            period_ns+=thread_time_ns()-start
            periods.append((row,turn,result))
            return result
        moving_lanes.TrafficHistory.repeated=timed
    choices=[]
    controls=replay(source,kit,camera,choices=choices,decision_times=times)
    assert len(choices)==len(times)==controls['turns']==controls['matching'],controls
    row=dict(controls=controls,choices_sha256=digest(json.dumps(choices,separators=(',',':')).encode()),
             camera_sha256=digest((camera/'pictures.json').read_bytes()),cpu_ms=sum(times)/1e6,
             p95_ms=float(np.percentile(times,95))/1e6,numpy=np.__version__,pillow=pillow)
    if audit:
        row.update(periods_sha256=digest(json.dumps(periods,separators=(',',':')).encode()),
                   queries=len(periods),found=sum(p[2] is not None for p in periods),period_cpu_ms=period_ns/1e6)
    return row


def compare(stock,trial,kit,cameras):
    roles={'release':stock,'candidate':trial}
    courses={}
    def run(role,course,flag):
        return json.loads(subprocess.check_output([sys.executable,__file__,'--worker',roles[role],kit,
                    cameras/('onward-trial-'+course),*(['--audit'] if flag else [])]))
    for course in COURSES:
        measurements={name:[] for name in roles}
        checks={name:[] for name in roles}
        for rep in range(3):
            order=list(roles) if rep%2==0 else list(reversed(roles))
            for role in order:
                measurements[role].append(run(role,course,False))
            for role in reversed(order):
                checks[role].append(run(role,course,True))
        all_rows=sum(measurements.values(),[])+sum(checks.values(),[])
        for key in ('choices_sha256','camera_sha256','controls'):
            assert all(r[key]==all_rows[0][key] for r in all_rows)
        for key in ('queries','found','periods_sha256'):
            assert len({r[key] for values in checks.values() for r in values})==1
        summary={name:dict(cpu_ms=median(v['cpu_ms'] for v in measurements[name]),
                           p95_ms=median(v['p95_ms'] for v in measurements[name]),
                           history_ms=median(v['period_cpu_ms'] for v in checks[name]),
                           queries=checks[name][0]['queries'],found=checks[name][0]['found']) for name in roles}
        courses[course]=dict(summary=summary,measurements=measurements,checks=checks)
        print(course,summary,file=sys.stderr,flush=True)
    totals={name:{metric:sum(c['summary'][name][metric] for c in courses.values())
                  for metric in ('cpu_ms','history_ms','queries','found')} for name in roles}
    gain=1-totals['candidate']['cpu_ms']/totals['release']['cpu_ms']
    speed=totals['release']['history_ms']/totals['candidate']['history_ms']
    passed=(gain>=.10 and speed>=2 and all(c['summary']['candidate']['cpu_ms']<=1.05*c['summary']['release']['cpu_ms'] for c in courses.values()))
    return dict(host=platform.platform(),python=sys.version.split()[0],games=courses,totals=totals,
                controls=sum(c['checks']['release'][0]['controls']['turns'] for c in courses.values()),cpu_reduction=gain,
                period_speedup=speed,passed=passed,source={key:digest((p/'moving_lanes.py').read_bytes()) for key,p in roles.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--worker',action='store_true')
    parser.add_argument('--audit',action='store_true')
    parser.add_argument('--candidate',type=Path)
    parser.add_argument('paths',nargs='+',type=Path)
    opts=parser.parse_args()
    paths=[p.resolve() for p in opts.paths]
    if opts.candidate:
        paths.insert(1,opts.candidate.resolve())
    record=worker(*paths,opts.audit) if opts.worker else compare(*paths)
    print(json.dumps(record,indent=2,allow_nan=False))

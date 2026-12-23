"""Count real decisions on which the full-health policy saw or used a complete horizon."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from courses import HERE, PRIMARY, REMAINING
from pair import inspect,read,save


def coverage(folder,source,kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(folder/'practice.json')['notebook_sha256']==builds['trial']['notebook']
    original_race=agent.race_action
    original_check=agent.scoring_lane_blocked_twice
    states={}
    current=None

    def drive(obs,*args,**kwargs):
        nonlocal current
        current=obs.frame
        return original_race(obs,*args,**kwargs)

    def observed(boxes,contact,cadence,speed,line):
        enabled=original_check(boxes,contact,cadence,speed,line)
        visible=contact[1]-8-round(speed*(cadence+agent.TRACK_PLAN_TICKS))>=0
        assert current is not None and (not enabled or visible)
        state=(visible,enabled)
        assert current not in states or states[current]==state
        states[current]=state
        return enabled

    with patch.object(agent,'race_action',drive), patch.object(agent,'scoring_lane_blocked_twice',observed):
        result=inspect(folder,'trial',replay_only=True,builds=builds)
    assert result['matches']==len(result['choices'])
    return dict(controls=result['matches'],full_health=len(states),visible=sum(v for v,_ in states.values()),
                repriced=sum(e for _,e in states.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('root','source','kit'): p.add_argument(key,type=Path)
    p.add_argument('--one',action='store_true')
    p.add_argument('--group',choices=('familiar','unseen'))
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    root,source,kit=(v.resolve() for v in (a.root,a.source,a.kit))
    if a.one:
        print(json.dumps(coverage(root,source,kit)))
    else:
        groups=(a.group,) if a.group else ('familiar','unseen')
        repeats=read(HERE/'repeat-registration.json') if (HERE/'repeat-registration.json').exists() else {}
        for group in groups:
            names=PRIMARY if group=='familiar' else REMAINING
            def replay(n):
                base=group+'-repeat' if n in repeats.get(group,()) else group
                folder=root/base/n/(n+'-trial')
                result=subprocess.check_output([sys.executable,__file__,folder,source,kit,'--one'])
                return n,json.loads(result)
            with ThreadPoolExecutor(3) as workers:
                rows=dict(workers.map(replay,names))
            totals={k:sum(r[k] for r in rows.values()) for k in ('controls','full_health','visible','repriced')}
            report=dict(roads=rows,totals=totals,used_on_roads=sum(bool(r['repriced']) for r in rows.values()))
            path=HERE/(group+'-coverage.json')
            if a.check: assert report==read(path)
            else: save(path,report)
            print(group,totals,report['used_on_roads'],flush=True)

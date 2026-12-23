"""Verify how the two frozen notebooks divide the old trial's changed steering choices."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from triplets import HERE
from pair import read,save,inspect


def replay(folder,source,kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    identities=read(HERE/'builds.json')
    code=sha256((source/'agent.py').read_bytes()).hexdigest()
    permitted={i['agent'] for i in identities.values()}|{read(HERE.parent/'builds.json')['trial']['agent']}
    assert code in permitted
    observations={}
    normal=agent.track_course
    def plan(line,hazards,pickups,car,obs,speed,**costs):
        center=agent.scoring_stripe_center(line)
        after=min(247,max(8,car[0]+agent.pending_track_motion(obs,obs.info['grid_frames'])))
        if center is not None:
            observations[obs.frame]=(abs(car[0]-center)>7 and abs(after-center)<=7)
        return normal(line,hazards,pickups,car,obs,speed,**costs)
    with patch.object(agent,'track_course',plan):
        report=inspect(folder,'release',True,builds=identities)
    return [(r['frame'],r['choice'],observations.get(r['frame'])) for r in report['choices']]


def compare(root,players,original_trial):
    previous=read(HERE.parent/'archived.json')
    identities=read(HERE/'builds.json')
    for role in ('returning','other'):
        assert sha256((players/role/'agent.py').read_bytes()).hexdigest()==identities[role]['agent']
    assert sha256((original_trial/'agent.py').read_bytes()).hexdigest()==read(HERE.parent/'builds.json')['trial']['agent']
    def road(name):
        race=root/name/(name+'-release')
        assert read(race/'practice.json')['notebook_sha256']==identities['release']['notebook']
        originals=[json.loads(v) for v in (race/'turns.jsonl').read_bytes().splitlines()]
        data=[]
        for source in (original_trial,players/'returning',players/'other'):
            data.append(json.loads(subprocess.check_output([sys.executable,__file__,'--agent',race,source,players/'kit'])))
        changed={'returning':[],'other':[]}
        failures=[]
        checked=0
        for old,whole,yes,no in zip(originals,*data,strict=True):
            tick=old['frame'];release=[old['tool'],old['params']]
            assert tick==whole[0]==yes[0]==no[0] and whole[2]==yes[2]==no[2]
            if whole[2] is not None:checked+=1
            expected=(whole[1],release) if whole[2] else (release,whole[1])
            if (yes[1],no[1])!=expected:
                failures.append(tick)
            for label,new in (('returning',yes),('other',no)):
                if new[1]!=release:changed[label].append(tick)
        full=[r['frame'] for r,new in zip(originals,data[0],strict=True) if [r['tool'],r['params']]!=new[1]]
        assert full==previous[name]['changed_frames']
        return name,dict(requests=len(originals),measured_stripe=checked,changed=changed,unexplained=failures)
    with ThreadPoolExecutor(max_workers=2) as pool:
        return dict(pool.map(road,previous))


if __name__=='__main__':
    if sys.argv[1:2]==['--agent']:
        print(json.dumps(replay(*(Path(s).resolve() for s in sys.argv[2:]))))
    else:
        p=argparse.ArgumentParser(description=__doc__)
        for k in ('earlier','players','original_trial'):p.add_argument(k,type=Path)
        p.add_argument('--check',action='store_true');a=p.parse_args()
        rows=compare(a.earlier.resolve(),a.players.resolve(),a.original_trial.resolve())
        if a.check:assert rows==read(HERE/'partition.json')
        else:save(HERE/'partition.json',rows)
        print({name:[len(row['changed'][r]) for r in ('returning','other')]+[len(row['unexplained'])] for name,row in rows.items()})

"""Reconstruct the road visible at the three disputed steering decisions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from courses import HEALTH,HERE
from pair import read,save
sys.path.insert(0,str(HEALTH/'pictured-car-center'))
from score_ink import recorded_plan


def measure(root, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    selected=read(HERE/'builds.json')['release']
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==selected['agent']
    measured={}
    for road,group,tick in [('z3','primary',672),('t','primary',1844),('v','regression',2116)]:
        folder=root/group/road/(road+'-release')
        assert read(folder/'practice.json')['notebook_sha256']==selected['notebook']
        turn,=[r for line in (folder/'turns.jsonl').read_bytes().splitlines() if (r:=json.loads(line))['frame']==tick]
        fact=dict(frame=tick,tool=turn['tool'],params=turn['params'],image=turn['image_sha256'])
        state,picture=recorded_plan(agent,folder,fact)
        x,y,_=state['queued_contact']
        cadence=state['obs'].info['grid_frames']
        speed=state['scroll_speed']
        tops=[y-8-round(speed*(cadence+t)) for t in range(1,27)]
        measured[road]=dict(frame=tick,seconds=tick/state['obs'].info['fps'],image=fact['image'],
                            committed=[x,y],cadence=cadence,pixels_per_tick=speed,
                            visible_ticks=sum(row>=0 for row in tops),planner_ticks=len(tops),
                            final_top_row=tops[-1],field_height=picture.height)
    return measured


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('previous','source','kit'): p.add_argument(key,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    report=measure(a.previous.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check: assert report==read(HERE/'horizon.json')
    else: save(HERE/'horizon.json',report)
    print({key:(r['visible_ticks'],r['final_top_row']) for key,r in report.items()})

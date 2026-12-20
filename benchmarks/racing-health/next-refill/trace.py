"""Replay original game packets and expose the predicted contacts at a chosen frame."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace


def replay(folder, source, sdk, role, witness):
    sys.path[:0] = [str(source),str(sdk)]
    import agent
    directory = folder/'pictures'
    if not directory.is_dir():
        directory = folder.parent/'pictures'

    @lru_cache(maxsize=8)
    def picture(digest):
        data=(directory/(digest+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==digest
        return data

    state=agent.RaceScroll()
    course, route = agent.track_course, agent.footprint_route
    evidence={}
    changed=[]
    context=None
    def measured_course(line, hazards, pickups, player, obs, *args, **kwargs):
        nonlocal context
        if obs.frame == witness:
            x,y,_=player
            mask=pickups.copy()
            mask.paste(0,(x-8,y-8,x+9,y+9))
            cadence=obs.info['grid_frames']
            origin=min(247,max(8,x+agent.pending_track_motion(obs,cadence)))
            context=(mask,origin)
        return course(line,hazards,pickups,player,obs,*args,**kwargs)

    def measured_route(blocked,healing,ys,shifts,columns,rows,start_x,start_y,prefix,**prices):
        if context is not None:
            mask,origin=context
            boxes=agent.component_boxes(mask)
            full=route(blocked,healing,ys,shifts,columns,rows,start_x,start_y,len(shifts),**prices)
            assert full is not None
            px,py=start_x,start_y
            paid=False
            path=[]
            for tick,(shift,move) in enumerate(zip(shifts,full,strict=True),1):
                dx,dy=((0,0),(-1,0),(1,0),(0,-1),(0,1))[move]
                px,py=px+dx,py+dy
                x=origin+(px-start_x)*agent.TRACK_SPEED
                row=ys[py]-shift
                touched=bool(healing[row] & (1<<px))
                nearby=[list(b) for b in boxes if b[0]<=x+7 and b[2]>x-7 and b[1]<=row+7 and b[3]>row-7]
                credited=touched and (not prices.get('single_credit',False) or not paid)
                paid |= touched
                path.append(dict(tick=tick,x=x,y=ys[py],picture_row=row,overlap=touched,credit=credited,boxes=nearby))
            evidence.update(path=path,bonus=prices['credit_value'],
                            credited_ticks=[p['tick'] for p in path if p['credit']])
        return route(blocked,healing,ys,shifts,columns,rows,start_x,start_y,prefix,**prices)

    agent.track_course, agent.footprint_route=measured_course,measured_route
    matched=0
    try:
        with (folder/'packets.jsonl').open() as packets, (folder/'turns.jsonl').open() as turns:
            for p,t in zip(packets,turns,strict=True):
                p,t=json.loads(p),json.loads(t)
                if 'info' in p:info=p.pop('info')
                assert p['frame']==t['frame'] and p['image']==t['image_sha256']
                if p['frame']==witness:evidence.update(frame=witness,jpeg=p['image'])
                p['image']=picture(p['image'])
                p['frames']=[(sec,picture(h)) for sec,h in p['frames']]
                context=None
                result=agent.race_action(SimpleNamespace(info=info,**p),state)
                requested=[result.tool,result.params]
                if p['frame']==witness:evidence['requested']=requested
                if requested==[t['tool'],t['params']]:
                    matched+=1
                else:
                    changed.append({'frame':p['frame'],'recorded':[t['tool'],t['params']],'replayed':requested})
    finally:
        agent.track_course,agent.footprint_route=course,route
    return dict(role=role,matched=matched,changed=changed,witness=evidence)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for n in ('folder','source','sdk'):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    p.add_argument('role')
    p.add_argument('--frame',type=int,default=72)
    a=p.parse_args()
    print(json.dumps(replay(a.folder,a.source,a.sdk,a.role,a.frame),indent=2))

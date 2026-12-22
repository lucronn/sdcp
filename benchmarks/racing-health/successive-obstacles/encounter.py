"""Inspect the two visible contacts on the exact public request that changed the first move."""
import argparse
from functools import lru_cache
from pathlib import Path
import json
import sys
from types import SimpleNamespace

from pair import HERE, read
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from race_packets import CATALOG,restore


def explain(race,source,kit,frame,expected):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    trace={}
    detect=agent.successive_track_obstacles
    def sampled(boxes,player,obs,scroll_speed):
        active=detect(boxes,player,obs,scroll_speed)
        if obs.frame==frame:
            cadence=obs.info['grid_frames'];x,y,health=player
            qx=min(247,max(8,x+agent.pending_track_motion(obs,cadence)))
            qy=min(249,max(8,y+agent.TRACK_SPEED*agent.planned_axis_motion(obs,'ArrowUp','ArrowDown')))
            far=qy-8-round(scroll_speed*(cadence+agent.TRACK_PLAN_TICKS))
            near=qy+8-round(scroll_speed*cadence)
            boxes=[list(b) for b in boxes if b[0]<=qx+8 and b[2]>qx-8 and b[3]>far and b[1]<=near]
            trace.update(active=active,car=[x,y],fill=health,queued_car=[qx,qy],scroll=scroll_speed,
                         bounds=[qx-8,far,qx+8,near],obstacles=boxes)
        return active
    @lru_cache(maxsize=32)
    def picture(key):
        return (race/'pictures'/(key+'.jpg')).read_bytes()
    policy=agent.Agent()
    catalog=None
    agent.successive_track_obstacles=sampled
    try:
        for line in (race/'packets.jsonl').read_bytes().splitlines():
            packet=json.loads(line)
            catalog=packet.get(CATALOG,catalog)
            obs=SimpleNamespace(**restore(packet,catalog,picture))
            action=policy.step(obs,catalog)
            if obs.frame==frame:
                assert [action.tool,action.params]==expected
                assert trace['active'] and len(trace['obstacles'])>=2
                trace.update(frame=frame,image=packet['image'])
                return trace
    finally:
        agent.successive_track_obstacles=detect
    raise ValueError('First change is missing from original camera')


def figure(race,report,output):
    from PIL import Image,ImageDraw
    from obstacle_film import text,INK,GREEN,PAPER
    field=Image.open(race/'pictures'/(report['image']+'.jpg')).convert('RGB').crop((64,64,576,576))
    annotated=field.copy()
    draw=ImageDraw.Draw(annotated)
    for l,t,r,b in report['obstacles']:
        draw.rectangle((l*2-3,t*2-3,r*2+1,b*2+1),outline='#76173b',width=3)
    x,far,right,near=report['bounds']
    for col in (x,right):
        for y in range(max(0,far*2),min(511,near*2),13):
            draw.line((col*2,y,col*2,min(511,y+6)),fill='#104c48',width=2)
    out=Image.new('RGB',(1200,682),PAPER);board=ImageDraw.Draw(out)
    text(board,46,24,'What the trial saw before changing its move',38,bold=True)
    text(board,53,89,f"Original camera · {report['frame']/20:.2f} s",24,INK,True)
    text(board,639,89,'Obstacles in the car’s path',24,GREEN,True)
    out.paste(field,(50,132));out.paste(annotated,(641,132));out.save(output,quality=94,optimize=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ('races','sources','result','output'):
        cli.add_argument(n,type=Path)
    cli.add_argument('--figure',type=Path)
    a=cli.parse_args();change=read(a.result)['roads']['e']['first_same_request_change']
    race=a.races/'e/e-release'
    report=explain(race,(a.sources/'trial').resolve(),(a.sources/'kit').resolve(),change['frame'],change['trial'])
    a.output.write_text(json.dumps(report,indent=2)+'\n')
    if a.figure:
        figure(race,report,a.figure)

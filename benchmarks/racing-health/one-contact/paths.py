"""Reconstruct both plans on the same unmodified organizer request and locate projected contacts."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

from race_pair import STUDY, read
sys.path.insert(1,str(STUDY.parent/'visible-cap'))
from race_packets import CATALOG,restore


def read_plan(race, sources, role, change):
    """Run one packaged entrant in isolation and expand its own native route."""
    sys.path[:0] = [str(sources/role),str(sources/'kit')]
    import agent

    original_solver = agent.footprint_route
    original_course = agent.track_course
    target = change['frame']
    report = {}

    def course(line, hazards, pickups, car, obs, speed, **kw):
        if obs.frame == target:
            x,y,_ = car
            if role == 'trial':
                x,y,phase = kw['queued_contact']
                report['phase'] = phase
            else:
                cadence = obs.info['grid_frames']
                x = min(247,max(8,x+agent.pending_track_motion(obs,cadence)))
                y = min(249,max(8,y+agent.TRACK_SPEED*agent.planned_axis_motion(obs,'ArrowUp','ArrowDown')))
            report.update(frame=obs.frame,car=list(car),queued=[x,y],scroll=speed)
        return original_course(line,hazards,pickups,car,obs,speed,**kw)

    def solve(hit, gain, ys, shifts, columns, rows, sx, sy, prefix, **kwargs):
        args = (hit,gain,ys,shifts,columns,rows,sx,sy)
        committed = original_solver(*args,prefix,**kwargs)
        if report.get('frame') == target:
            full = original_solver(*args,len(shifts),**kwargs)
            assert full[:prefix] == committed
            ix,iy = sx,sy
            points = []
            for tick,move in enumerate(full):
                dx,dy = ((0,0),(-1,0),(1,0),(0,-1),(0,1))[move]
                ix,iy = ix+dx,iy+dy
                y = ys[iy]-shifts[tick]
                points.append(dict(tick=tick+1,x=report['queued'][0]+(ix-sx)*agent.TRACK_SPEED,
                                   y=y,move=move,orange=bool(hit[y] & (1<<ix))))
            report.update(prefix=prefix,points=points)
        return committed

    @lru_cache(maxsize=48)
    def picture(key):
        data = (race/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    agent.footprint_route,agent.track_course = solve,course
    catalog = None
    policy = agent.Agent()
    for line in (race/'packets.jsonl').read_bytes().splitlines():
        packet = json.loads(line)
        catalog = packet.get(CATALOG,catalog)
        obs = SimpleNamespace(**restore(packet,catalog,picture))
        action = policy.step(obs,catalog)
        if obs.frame == target:
            assert [action.tool,action.params] == change[role]
            assert len(report['points']) == 26
            report['image'] = packet['image']
            assert change.get('release_image',report['image']) == report['image']
            return report
    raise ValueError('Original observation missing')


def explain(race,sources,change):
    if change is None:
        return None
    reports = {}
    for role in ('release','trial'):
        output = subprocess.check_output([sys.executable,__file__,'--route',race,sources,role,json.dumps(change)])
        reports[role] = json.loads(output)
    old,new = reports['release'],reports['trial']
    assert all(old[k] == new[k] for k in ('image','frame','scroll','car','prefix'))
    return {**{k:new[k] for k in ('image','frame','scroll','car','prefix')},
            'queued':{k:r['queued'] for k,r in reports.items()},'phase':new['phase'],
            **{k:r['points'] for k,r in reports.items()}}


def render(race,trace,path):
    from PIL import Image,ImageDraw,ImageFont
    fonts=STUDY.parents[2]/'site/fonts'
    def font(n):
        return ImageFont.truetype(str(fonts/'dm-sans-bold.ttf'),n)
    canvas=Image.new('RGB',(1200,735),'#f7f4ec');draw=ImageDraw.Draw(canvas)
    draw.text((44,22),'Two plans from the same picture',font=font(43),fill='#1b2e28')
    draw.text((46,89),f"Race clock {trace['frame']/20:.2f} s. Dots show the next 26 projected positions.",font=font(22),fill='#43564d')
    with Image.open(race/'pictures'/(trace['image']+'.jpg')) as im:
        field=im.convert('RGB').crop((64,64,576,576))
    for role,x,label in [('release',48,'Released plan'),('trial',640,'One-contact plan')]:
        annotated=field.copy()
        overlay=ImageDraw.Draw(annotated)
        points=trace[role]
        coords=[(p['x']*2,p['y']*2) for p in points]
        overlay.line(coords,fill='#075c4c',width=3)
        for n,(px,py) in enumerate(coords):
            color='#982049' if points[n]['orange'] else '#075c4c'
            overlay.ellipse((px-3,py-3,px+3,py+3),fill=color)
        draw.text((x,135),label,font=font(25),fill='#1b2e28')
        canvas.paste(annotated,(x,181))
    draw.text((46,702),'Red dots mark positions where the car would clip an orange obstacle.',font=font(18),fill='#43564d')
    canvas.save(path,quality=93,optimize=True)


if __name__=='__main__':
    if sys.argv[1:2]==['--route']:
        _,_,race,sources,role,change=sys.argv
        print(json.dumps(read_plan(Path(race),Path(sources),role,json.loads(change))))
        sys.exit(0)
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ('races','sources','results','output'):
        cli.add_argument(n,type=Path)
    cli.add_argument('--figure',type=Path)
    a=cli.parse_args()
    cases=read(a.results)['roads']
    traces={n:explain(a.races/n/(n+'-release'),a.sources.resolve(),cases[n]['first_same_request_change'])
            for n in ('e','a')}
    a.output.write_text(json.dumps(traces,indent=2)+'\n')
    if a.figure and traces['e']:
        render(a.races/'e/e-release',traces['e'],a.figure)

"""Reconstruct both practice scoreboards, replay eight fixture courses and check the frozen planners."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from runtime import HERE, unpack

sys.path.insert(0,str(HERE.parent/'visible-cap'))
from check import check_game, pair
sys.path.insert(0,str(HERE.parent/'courses'))
from fast_courses import FastCourse

def read(path):
    return json.loads(path.read_bytes())


def course_results(role, exact_pictures, *, directory=HERE, seed_start=81371, seed_step=509):
    summaries=read(directory/'courses'/(role+'.json'))
    with gzip.open(directory/'courses'/(role+'.jsonl.gz'),'rt') as log:
        for index, summary in enumerate(summaries):
            seed=seed_start+seed_step*index
            assert seed==summary['seed']
            game=FastCourse(seed,False)
            game.rates=([6,9,12,15,18,21],[12,15,18,21,24],[6])[index%3]
            while game.tick<900 and game.hp>0:
                i,frame,digest,tool,params,*after=json.loads(next(log))
                assert i==index and frame==game.tick and tool in ('skip','sequence')
                if exact_pictures:
                    assert sha256(game.observation().image).hexdigest()==digest,(role,i,frame)
                game.advance(SimpleNamespace(tool=tool,params=params))
                assert after==[game.tick,game.score,round(game.hp,5),game.hits,game.potions]
            assert summary==dict(seed=seed,ticks=game.tick,score=game.score,health=round(game.hp,5),
                                 hits=game.hits,pickups=game.potions)
        assert next(log,None) is None
    assert len(summaries)==8
    return dict(score=sum(s['score'] for s in summaries),completed=sum(s['ticks']==900 for s in summaries),
                hits=sum(s['hits'] for s in summaries),pickups=sum(s['pickups'] for s in summaries))


def recorded_collection(actor):
    wanted={int(t):h for t,h in read(HERE/'collection-frames.json').items()}
    members={'pictures/'+h+'.jpg' for h in wanted.values()}
    log='mac-installed/packets.jsonl'
    original={}
    with tarfile.open(HERE.parent/'visible-cap/races.tar.xz','r|xz') as archive:
        for m in archive:
            if m.name in members or m.name==log:
                original[m.name]=archive.extractfile(m).read()
    delivered={round(t*20):h for p in map(json.loads,original[log].splitlines()) for t,h in p['frames']}
    observed=[]
    for tick,h in sorted(wanted.items()):
        data=original['pictures/'+h+'.jpg']
        assert delivered[tick]==h==sha256(data).hexdigest()
        colors=actor.race_colors(actor.track_image(data))
        x,y,fill=actor.track_player(colors.car,colors.filled)
        expected_top=28+6*(tick-72)
        boxes=[list(b) for b in actor.component_boxes(colors.pickups)
               if 4<=b[2]-b[0]<=10 and 4<=b[3]-b[1]<=10 and abs(b[0]-122)<=1
               and abs(b[1]-expected_top)<=1]
        observed.append(dict(frame=tick,car=[x,y],fill=round(fill,4),square=boxes))
    by_tick={r['frame']:r for r in observed}
    assert all(len(by_tick[t]['square'])==1 for t in (72,76,80,84,88))
    assert .60<=by_tick[88]['fill']<=.63 and by_tick[91]['fill']==1 and not by_tick[91]['square']
    return observed


def archived_picture(actor):
    data=(HERE/'diagnostic.jpg').read_bytes()
    colors=actor.race_colors(actor.track_image(data))
    x,y,_=actor.track_player(colors.car,colors.filled)
    mask=colors.pickups.copy()
    mask.paste(0,(x-8,y-8,x+9,y+9))
    boxes=actor.component_boxes(mask)
    totals={}
    for role in ('installed','candidate'):
        replay=read(HERE/('archive-'+role+'.json'))
        assert replay['matched']+len(replay['changed'])==374
        witness=replay['witness']
        assert witness['frame']==72 and witness['jpeg']==sha256(data).hexdigest()
        credited=[]
        for step in witness['path']:
            x,row=step['x'],step['picture_row']
            hit=bool(mask.crop((x-7,row-7,x+8,row+8)).getbbox())
            assert step['overlap']==hit
            observed=[list(b) for b in boxes if b[0]<=x+7 and b[2]>x-7 and b[1]<=row+7 and b[3]>row-7]
            assert step['boxes']==observed
            earns=hit and (role=='installed' or not credited)
            assert earns==step['credit']
            if earns:
                credited.append(step['tick'])
                assert observed==[[122,28,130,35]]
        assert credited==witness['credited_ticks']
        totals[role]=dict(credited_ticks=credited,original_moves_matched=replay['matched'])
    assert totals['installed']['original_moves_matched']==374
    totals['recorded_collection']=recorded_collection(actor)
    return totals


def replay_controls(extracted,work,runtimes,sdk):
    def run(folder,role,frame):
        args=[sys.executable,HERE/'trace.py',folder,runtimes[role],sdk,role,'--frame',str(frame)]
        return json.loads(subprocess.check_output(args))
    fresh=read(HERE/'control-replays.json')
    for name,stored in fresh.items():
        role=name.split('-')[-1]
        assert run(extracted/name,role,0)==stored
    old=work/'previous-race'
    with tarfile.open(HERE.parent/'visible-cap/races.tar.xz') as archive:
        archive.extractall(old,filter='data')
    for role in runtimes:
        assert run(old/'mac-installed',role,72)==read(HERE/('archive-'+role+'.json'))


def verify(extracted,work,exact_pictures,sdk=None):
    builds=read(HERE/'builds.json')
    served=read(HERE/'served.json')
    candidate=unpack('candidate',work/'candidate')
    base=unpack('installed',work/'installed',compile_helpers=sdk is not None)
    for p in candidate.glob('*.py'):
        if p.name not in ('agent.py','mask_windows.py'):
            assert p.read_bytes()==(base/p.name).read_bytes()
    tested=json.loads(subprocess.check_output([sys.executable,HERE/'check_solver.py',candidate]))
    assert tested==read(HERE/'solver.json')
    sys.path.insert(0,str(candidate))
    import agent
    def picture(h):
        data=(extracted/'pictures'/(h+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==h
        return data
    games={}
    for host in ('mac','linux'):
        for role in ('installed','candidate'):
            name=host+'-'+role
            folder=extracted/name
            result=check_game(folder,agent,picture,builds[role],90,day='2026-12-27',
                              expected_salt='sdcp-next-refill-'+host)
            s,turns,_,_=result
            practice=read(folder/'practice.json')
            stats=read(folder/'gga_run_details.json')['per_game_results'][0]['cadence_stats']
            assert served[name]['agent.py']==practice['source_sha256']==builds['agent.py'][role]
            assert served[name]['mask_windows.py']==builds['mask_windows.py'][role]
            for a,b in zip(turns,turns[1:]):
                assert a['tool']==b['previous']['tool'] and b['previous']['run_frame']<=b['frame']
            s['replaced']=stats['replaced']
            games[name]=result
    pairs={h:pair(h,games) for h in ('mac','linux')}
    courses={r:course_results(r,exact_pictures) for r in ('installed','candidate')}
    courses_ok=(courses['candidate']['score']>=courses['installed']['score'] and
                courses['candidate']['completed']>=courses['installed']['completed'])
    race_ok=(all(p['difference']>=0 and p['extra_finishes']<=0 for p in pairs.values()) and
             sum(p['difference'] for p in pairs.values())>=3 and
             all(s[0]['decisions']==449 and s[0]['replaced']==0 for s in games.values()))
    fresh=read(HERE/'control-replays.json')
    assert set(fresh)==set(games)
    assert all(not fresh[k]['changed'] and fresh[k]['matched']==v[0]['decisions'] for k,v in games.items())
    selected=read(HERE/'selection.json')
    assert selected['long_race_qualified']==(race_ok and courses_ok)
    if not selected['long_race_qualified']:
        assert selected['selected']=='installed'
        assert selected['active_notebooks']==dict.fromkeys(('mac','linux'),builds['installed'])
    if sdk is not None:
        replay_controls(extracted,work,{'installed':base,'candidate':candidate},sdk)
    return dict(games={n:x[0] for n,x in games.items()},pairs=pairs,generated=courses,
                archived=archived_picture(agent),solver=tested,organizer_gate=race_ok,
                independent_gate=courses_ok,qualified_for_long_race=race_ok and courses_ok)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--exact-fixture-jpegs',action='store_true')
    p.add_argument('--sdk',type=Path,help='Also replay all contestant decisions with the official gga protocol')
    args=p.parse_args()
    with TemporaryDirectory() as tmp:
        work=Path(tmp);evidence=work/'runs';evidence.mkdir()
        with tarfile.open(HERE/'races.tar.xz') as a:
            a.extractall(evidence,filter='data')
        print(json.dumps(verify(evidence,work,args.exact_fixture_jpegs,args.sdk.resolve() if args.sdk else None),indent=2))
